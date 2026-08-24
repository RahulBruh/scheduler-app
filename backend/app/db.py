from sqlmodel import Session, SQLModel, create_engine, select

from .config import settings
from .models import Preferences

connect_args = {"check_same_thread": False} if "sqlite" in settings.database_url else {}
engine = create_engine(settings.database_url, connect_args=connect_args)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if session.exec(select(Preferences)).first() is None:
            session.add(Preferences(id=1))
            session.commit()


def get_session():
    with Session(engine) as session:
        yield session
