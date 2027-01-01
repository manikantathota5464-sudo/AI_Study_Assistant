"""
database.py - Database connection, session management, and startup initialization.

Supports:
1. Local SQLite (`study_assistant.db` inside the project folder)
2. Render Persistent Disk SQLite (e.g., `DB_PATH=/var/data/study_assistant.db`)
3. Production PostgreSQL (`DATABASE_URL=postgresql://...`)
"""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

import config
from models import (  # noqa: F401 - re-exported for convenience
    Badge,
    Base,
    ChatMessage,
    DailyActivity,
    DailyGoal,
    Download,
    ExamEvent,
    Note,
    NoteDownload,
    PointEvent,
    Quiz,
    QuizAttempt,
    Reward,
    Streak,
    StudyNote,
    StudySession,
    StudyTask,
    User,
    UserBadge,
    VisualArtifact,
)

_normalized_database_url = config.normalize_database_url(config.DATABASE_URL)
_db_url = make_url(_normalized_database_url)
_is_sqlite = _db_url.drivername.startswith("sqlite")

# Ensure parent folder exists for file-backed SQLite (including /var/data on Render)
if _is_sqlite and _db_url.database and _db_url.database != ":memory:":
    Path(_db_url.database).parent.mkdir(parents=True, exist_ok=True)

_engine_kwargs: dict = {"future": True}
if _is_sqlite:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs["pool_pre_ping"] = True

engine = create_engine(_normalized_database_url, **_engine_kwargs)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Turn on SQLite foreign-key enforcement so cascades and FKs always work."""
    if _is_sqlite:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


def init_db() -> None:
    """
    Create all database tables if they do not exist and seed the master `badges` catalog.
    Safe to call on every Streamlit startup.
    """
    Base.metadata.create_all(bind=engine)
    from crud import seed_badges

    with get_db() as session:
        seed_badges(session)


@contextmanager
def get_db() -> Iterator[Session]:
    """
    Transaction-safe database session context manager.
    Commits automatically on success, rolls back on error, and always closes.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
