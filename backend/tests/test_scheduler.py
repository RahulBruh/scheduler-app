from datetime import date, time

from agent.scheduler import generate_fixed_tasks
from app.models import Preferences


def by_category(tasks, category):
    return [t for t in tasks if t["category"] == category]


def test_monday_layout_workout_at_11am():
    prefs = Preferences(wake_time_default=time(4, 30), sleep_target_hours=7.5)
    monday = date(2026, 8, 24)  # a Monday
    tasks = generate_fixed_tasks(monday, prefs)

    workout = by_category(tasks, "workout")[0]
    assert workout["start_time"] == time(11, 0)

    coffee = by_category(tasks, "coffee")[0]
    assert coffee["start_time"] == time(7, 0)
    assert coffee["end_time"] == time(11, 0)  # capped at 11am, classes start 12:40

    titles = [t["title"] for t in by_category(tasks, "class")]
    assert titles == ["CS3: Intro to Software", "Computer Org & Architecture"]

    run = by_category(tasks, "run")[0]
    assert run["start_time"] == time(4, 30)
    assert run["end_time"] == time(5, 15)

    # Nothing should overlap on a well-formed default Monday, except the
    # instantaneous Wake up / Bedtime markers, which are labels, not blocks.
    real_blocks = [t for t in tasks if t["category"] != "sleep"]
    for i, a in enumerate(real_blocks):
        for b in real_blocks[i + 1 :]:
            assert not (a["start_time"] < b["end_time"] and b["start_time"] < a["end_time"])


def test_tuesday_layout_workout_at_5am_due_to_algorithms_conflict():
    prefs = Preferences(wake_time_default=time(4, 30), sleep_target_hours=7.5)
    tuesday = date(2026, 8, 25)
    tasks = generate_fixed_tasks(tuesday, prefs)

    workout = by_category(tasks, "workout")[0]
    assert workout["start_time"] == time(5, 15)  # right after the 4:30-5:15 run
    assert workout["end_time"] == time(6, 15)

    coffee = by_category(tasks, "coffee")[0]
    assert coffee["end_time"] == time(9, 40)  # capped at Algorithms' start, not 11am

    class_titles = [t["title"] for t in by_category(tasks, "class")]
    assert class_titles == ["Design/Analysis of Algorithms", "Intro to Linear Algebra"]


def test_workout_preference_override():
    prefs = Preferences(workout_slot_preference="11am")
    tuesday = date(2026, 8, 25)
    tasks = generate_fixed_tasks(tuesday, prefs)
    workout = by_category(tasks, "workout")[0]
    # 11am forced on a Tuesday collides with Algorithms (ends 11:05), so the
    # front of the workout gets trimmed off instead of dropping it entirely.
    assert workout["start_time"] == time(11, 5)
    assert workout["end_time"] == time(12, 0)


def test_late_wake_time_trims_coffee_block_instead_of_crashing():
    prefs = Preferences(wake_time_default=time(9, 0), sleep_target_hours=7)
    tuesday = date(2026, 8, 25)
    tasks = generate_fixed_tasks(tuesday, prefs)
    coffee = by_category(tasks, "coffee")
    # 7am-9:40am window before Algorithms still generated even though wake is 9am;
    # run now starts at 9am and gets trimmed by Algorithms at 9:40.
    run = by_category(tasks, "run")[0]
    assert run["start_time"] == time(9, 0)
    assert run["end_time"] <= time(9, 40)
    assert len(coffee) == 1
