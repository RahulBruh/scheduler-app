from datetime import date as date_, datetime, time
from typing import Optional

from sqlmodel import Field, SQLModel


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    date: date_ = Field(index=True)
    start_time: time
    end_time: time
    title: str
    category: str  # sleep | run | workout | class | coffee | assignment | custom
    source: str = "user"  # fixed | agent | user
    status: str = "pending"  # pending | done | skipped
    note: Optional[str] = None
    canvas_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Preferences(SQLModel, table=True):
    id: Optional[int] = Field(default=1, primary_key=True)
    wake_time_default: time = Field(default=time(4, 30))
    sleep_target_hours: float = Field(default=7.5)
    # "auto" follows the Tue/Thu-5am, other-days-11am rule; "5am"/"11am" pins it globally
    workout_slot_preference: str = Field(default="auto")


class AgentRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ran_at: datetime = Field(default_factory=datetime.utcnow)
    kind: str  # morning | night
    status: str  # ok | canvas_session_expired | error
    summary: Optional[str] = None


class PushDevice(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    expo_push_token: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
