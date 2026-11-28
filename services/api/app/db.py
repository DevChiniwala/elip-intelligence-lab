from datetime import UTC, datetime, timedelta
from threading import Lock
from uuid import uuid4

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

_clock_lock = Lock()
_last_clock = datetime.min


def uid() -> str:
    return str(uuid4())


def now() -> datetime:
    """UTC with strict process-local ordering even on repeated Windows clock ticks."""
    global _last_clock
    with _clock_lock:
        _last_clock = max(datetime.now(UTC).replace(tzinfo=None), _last_clock + timedelta(microseconds=1))
        return _last_clock


def naive(value: datetime) -> datetime:
    return value.astimezone(UTC).replace(tzinfo=None) if value.tzinfo else value


class Base(DeclarativeBase):
    pass


def make_engine(url: str):
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False, "timeout": 30} if url.startswith("sqlite") else {},
        pool_pre_ping=True,
    )
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def configure(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")

    return engine


engine = make_engine(settings().database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def session_dependency():
    with SessionLocal() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


def owned(session: Session, model, object_id: str, user_id: str):
    from app.errors import DomainError

    obj = session.get(model, object_id)
    if obj is None or obj.user_id != user_id:
        raise DomainError(404, "not_found", "This record was not found.")
    return obj
