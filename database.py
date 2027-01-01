"""
database.py - SQLite database connection, session management, and startup initialization.

Creates `study_assistant.db` right inside the project folder so you can inspect
every table directly with DB Browser for SQLite.
"""

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, event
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

# Ensure parent directory exists for any custom DATABASE_URL
if config.DATABASE_URL.startswith("sqlite:///"):
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)

_connect_args = {"check_same_thread": False} if config.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(config.DATABASE_URL, connect_args=_connect_args, future=True)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Turn on SQLite foreign-key enforcement so cascades and FKs always work."""
    if config.DATABASE_URL.startswith("sqlite"):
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
    Create all SQLite tables if they do not exist and seed the master `badges` catalog.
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
