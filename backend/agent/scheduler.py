"""Deterministic fixed-schedule generation and conflict resolution.

Priority order (lower number wins when two tasks overlap):
class > sleep > run > workout > coffee > assignment/custom.
"""

from datetime import date as date_, time
from typing import Optional

from app.config import settings
from app.models import Preferences

PRIORITY = {
    "class": 0,
    "sleep": 1,
    "run": 2,
    "workout": 3,
    "coffee": 4,
    "assignment": 5,
    "custom": 5,
}

MON_WED_CLASSES = [
    ("CS3: Intro to Software", time(12, 40), time(14, 5)),
    ("Computer Org & Architecture", time(14, 20), time(15, 45)),
]
TUE_THU_CLASSES = [
    ("Design/Analysis of Algorithms", time(9, 40), time(11, 5)),
    ("Intro to Linear Algebra", time(13, 0), time(14, 25)),
]


def classes_for_weekday(weekday: int):
    if weekday in (0, 2):  # Mon, Wed
        return MON_WED_CLASSES
    if weekday in (1, 3):  # Tue, Thu
        return TUE_THU_CLASSES
    return []


def _time_to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _minutes_to_time(m: int) -> time:
    m %= 24 * 60
    return time(m // 60, m % 60)


def add_minutes(t: time, minutes: int) -> time:
    return _minutes_to_time(_time_to_minutes(t) + minutes)


def subtract_hours(t: time, hours: float) -> time:
    return _minutes_to_time(_time_to_minutes(t) - round(hours * 60))


def _overlaps(a_start: time, a_end: time, b_start: time, b_end: time) -> bool:
    return a_start < b_end and b_start < a_end


def _trim(s: time, e: time, block_start: time, block_end: time):
    """Shrink candidate [s, e) so it no longer overlaps [block_start, block_end).

    Good enough for the small, hand-shaped fixed schedule below (never needs to
    split one candidate into two pieces around a block it fully contains).
    """
    if s >= block_start and e <= block_end:
        return None, None
    if s < block_start < e <= block_end:
        return s, block_start
    if block_start <= s < block_end < e:
        return block_end, e
    if s < block_start and e > block_end:
        return s, block_start
    return s, e


def _workout_slot(weekday: int, preference: str) -> str:
    if preference in ("5am", "11am"):
        return preference
    # auto: Tue/Thu default to right after the run, since the 11am slot would
    # run into Algorithms (ends 11:05). Other days default to 11am.
    return "5am" if weekday in (1, 3) else "11am"


def generate_fixed_tasks(d: date_, prefs: Preferences) -> list[dict]:
    weekday = d.weekday()
    tasks: list[dict] = []

    def try_add(title: str, start: Optional[time], end: Optional[time], category: str):
        if start is None or end is None or start >= end:
            return
        s, e = start, end
        # Sleep markers (Wake up / Bedtime) are instantaneous labels, not busy
        # blocks: they never block other tasks and are never trimmed themselves.
        if category == "sleep":
            tasks.append(
                {
                    "date": d,
                    "start_time": s,
                    "end_time": e,
                    "title": title,
                    "category": category,
                    "source": "fixed",
                }
            )
            return
        for existing in tasks:
            if existing["category"] == "sleep":
                continue
            if _overlaps(s, e, existing["start_time"], existing["end_time"]):
                if PRIORITY[category] <= PRIORITY[existing["category"]]:
                    return
                s, e = _trim(s, e, existing["start_time"], existing["end_time"])
                if s is None or s >= e:
                    return
        tasks.append(
            {
                "date": d,
                "start_time": s,
                "end_time": e,
                "title": title,
                "category": category,
                "source": "fixed",
            }
        )

    for title, start, end in classes_for_weekday(weekday):
        try_add(title, start, end, "class")

    wake = prefs.wake_time_default
    bedtime = subtract_hours(wake, prefs.sleep_target_hours)
    try_add("Wake up", wake, add_minutes(wake, 5), "sleep")
    try_add("Bedtime", bedtime, add_minutes(bedtime, 5), "sleep")

    run_start = wake
    run_end = add_minutes(wake, settings.run_duration_minutes)
    try_add("Morning Run", run_start, run_end, "run")

    slot = _workout_slot(weekday, prefs.workout_slot_preference)
    if slot == "5am":
        run_task = next((t for t in tasks if t["category"] == "run"), None)
        w_start = run_task["end_time"] if run_task else run_end
    else:
        w_start = settings.workout_late_slot
    w_end = add_minutes(w_start, settings.workout_duration_minutes)
    try_add("Workout", w_start, w_end, "workout")

    todays_classes = classes_for_weekday(weekday)
    first_class_start = todays_classes[0][1] if todays_classes else None
    coffee_end = (
        min(first_class_start, settings.coffee_latest_end)
        if first_class_start
        else settings.coffee_latest_end
    )
    try_add(f"Coffee shop ({settings.coffee_shop_name})", settings.coffee_start, coffee_end, "coffee")

    return sorted(tasks, key=lambda t: t["start_time"])


def place_agent_task(existing_tasks: list[dict], suggestion: dict) -> tuple[dict, bool]:
    """Fit an agent-suggested (assignment/custom) task around the day's existing
    tasks. Returns (task_dict, had_conflict)."""
    s, e = suggestion["start_time"], suggestion["end_time"]
    category = suggestion.get("category", "assignment")
    conflict = False
    for existing in existing_tasks:
        if _overlaps(s, e, existing["start_time"], existing["end_time"]):
            if PRIORITY[category] <= PRIORITY[existing["category"]]:
                conflict = True
                continue
            trimmed_s, trimmed_e = _trim(s, e, existing["start_time"], existing["end_time"])
            if trimmed_s is None or trimmed_s >= trimmed_e:
                conflict = True
                continue
            s, e = trimmed_s, trimmed_e
    task = dict(suggestion)
    task["start_time"], task["end_time"] = s, e
    task["source"] = "agent"
    return task, conflict
