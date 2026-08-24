"""Cron entrypoint: python -m agent.run_agent --kind morning|night

morning run (default 3:30am, before your 4-5am wake window) finalizes TODAY's
board. night run (default 9:30pm) preps TOMORROW's board with anything new
that showed up on Canvas that evening.
"""

import argparse
from datetime import date, timedelta
from datetime import time as time_

from sqlmodel import Session, select

from app.config import settings
from app.db import engine, init_db
from app.models import AgentRun, Task

from .canvas_scraper import get_canvas_content
from .llm_agent import parse_canvas_content
from .notifications import send_push_to_all
from .scheduler import place_agent_task


def run(kind: str = "manual") -> dict:
    init_db()
    with Session(engine) as session:
        content = get_canvas_content(settings.canvas_base_url, settings.canvas_storage_state_path)

        if not content.get("session_ok"):
            session.add(
                AgentRun(
                    kind=kind,
                    status="canvas_session_expired",
                    summary=content.get("error", "Saved Canvas session is no longer valid."),
                )
            )
            session.commit()
            send_push_to_all(
                session,
                "Canvas session expired",
                "Run scripts/save_canvas_session.py to log back in.",
            )
            return {"status": "canvas_session_expired"}

        today = date.today()
        target_date = today if kind == "morning" else today + timedelta(days=1)

        existing = session.exec(select(Task).where(Task.date == target_date)).all()
        yesterday_tasks = session.exec(
            select(Task).where(Task.date == today - timedelta(days=1))
        ).all()
        yesterday_notes = [
            {"title": t.title, "status": t.status, "note": t.note}
            for t in yesterday_tasks
            if t.note or t.status != "pending"
        ]

        try:
            result = parse_canvas_content(
                calendar_text=content.get("calendar_text", ""),
                dashboard_text=content.get("dashboard_text", ""),
                context={
                    "target_date": target_date.isoformat(),
                    "existing_tasks": [
                        {
                            "title": t.title,
                            "start": t.start_time.isoformat(),
                            "end": t.end_time.isoformat(),
                            "category": t.category,
                        }
                        for t in existing
                    ],
                    "yesterday_notes": yesterday_notes,
                },
            )
        except Exception as exc:  # noqa: BLE001 - surface any LLM/parsing failure as a recorded run
            session.add(AgentRun(kind=kind, status="error", summary=str(exc)[:500]))
            session.commit()
            return {"status": "error", "detail": str(exc)}

        existing_dicts = [
            {"start_time": t.start_time, "end_time": t.end_time, "category": t.category}
            for t in existing
        ]
        added = 0
        for suggestion in result.get("assignments", []):
            if suggestion.get("suggested_date") != target_date.isoformat():
                continue  # only place tasks for the date this run owns
            try:
                s = time_.fromisoformat(suggestion["suggested_start"])
                e = time_.fromisoformat(suggestion["suggested_end"])
            except (KeyError, ValueError):
                continue

            placed, _conflict = place_agent_task(
                existing_dicts,
                {
                    "start_time": s,
                    "end_time": e,
                    "category": "assignment",
                    "title": suggestion.get("title", "Assignment"),
                    "canvas_url": suggestion.get("canvas_url"),
                },
            )
            task = Task(date=target_date, **placed)
            session.add(task)
            existing_dicts.append(
                {"start_time": task.start_time, "end_time": task.end_time, "category": "assignment"}
            )
            added += 1

        summary_parts = [f"{added} Canvas-derived task(s) added for {target_date.isoformat()}."]
        summary_parts.extend(result.get("reschedule_notes", []))
        summary = " ".join(summary_parts)

        session.add(AgentRun(kind=kind, status="ok", summary=summary))
        session.commit()

        if added or result.get("reschedule_notes"):
            send_push_to_all(session, "Schedule updated", summary, deep_link_date=target_date.isoformat())

        return {"status": "ok", "added": added, "reschedule_notes": result.get("reschedule_notes", [])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["morning", "night"], required=True)
    args = parser.parse_args()
    print(run(kind=args.kind))
