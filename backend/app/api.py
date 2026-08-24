from calendar import monthrange
from datetime import date as date_, time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from .auth import require_bearer_token
from .db import get_session
from .models import AgentRun, Preferences, PushDevice, Task

router = APIRouter(dependencies=[Depends(require_bearer_token)])


class TaskCreate(BaseModel):
    date: date_
    start_time: time
    end_time: time
    title: str
    category: str = "custom"
    note: Optional[str] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    status: Optional[str] = None  # pending | done | skipped
    note: Optional[str] = None


class DeviceRegister(BaseModel):
    expo_push_token: str


def _ensure_day_generated(session: Session, day: date_) -> list[Task]:
    from agent.scheduler import generate_fixed_tasks

    existing = session.exec(select(Task).where(Task.date == day)).all()
    # Only skip generation if the daily skeleton itself already exists - a day
    # can otherwise have agent-added assignment tasks (from a run that fired
    # before anyone opened this date) with no fixed anchors yet.
    if any(t.source == "fixed" for t in existing):
        return sorted(existing, key=lambda t: t.start_time)

    prefs = session.get(Preferences, 1) or Preferences(id=1)
    for fixed in generate_fixed_tasks(day, prefs):
        session.add(Task(**fixed))
    session.commit()
    return sorted(session.exec(select(Task).where(Task.date == day)).all(), key=lambda t: t.start_time)


@router.get("/days/{day}")
def get_day(day: date_, session: Session = Depends(get_session)):
    tasks = _ensure_day_generated(session, day)
    last_run = session.exec(select(AgentRun).order_by(AgentRun.ran_at.desc())).first()
    return {
        "date": day,
        "tasks": tasks,
        "last_agent_run": last_run,
    }


@router.get("/calendar")
def get_calendar(month: str, session: Session = Depends(get_session)):
    year, mon = (int(x) for x in month.split("-"))
    days_in_month = monthrange(year, mon)[1]
    summary = []
    for day_num in range(1, days_in_month + 1):
        d = date_(year, mon, day_num)
        tasks = session.exec(select(Task).where(Task.date == d)).all()
        summary.append(
            {
                "date": d,
                "total": len(tasks),
                "done": sum(1 for t in tasks if t.status == "done"),
                "pending": sum(1 for t in tasks if t.status == "pending"),
                "skipped": sum(1 for t in tasks if t.status == "skipped"),
            }
        )
    return summary


@router.post("/tasks", response_model=Task)
def create_task(payload: TaskCreate, session: Session = Depends(get_session)):
    task = Task(**payload.model_dump(), source="user")
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@router.patch("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, payload: TaskUpdate, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    from datetime import datetime

    task.updated_at = datetime.utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@router.post("/devices")
def register_device(payload: DeviceRegister, session: Session = Depends(get_session)):
    existing = session.exec(
        select(PushDevice).where(PushDevice.expo_push_token == payload.expo_push_token)
    ).first()
    if existing:
        return existing
    device = PushDevice(expo_push_token=payload.expo_push_token)
    session.add(device)
    session.commit()
    session.refresh(device)
    return device


@router.post("/agent/run")
def trigger_agent_run(kind: str = "manual"):
    from agent.run_agent import run

    return run(kind=kind)
