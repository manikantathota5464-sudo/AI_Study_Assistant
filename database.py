"""
database.py - Database connection, session management, and startup initialization.

Supports:
1. Local SQLite (`study_assistant.db` inside the project folder)
2. Render Persistent Disk SQLite (e.g., `DB_PATH=/var/data/study_assistant.db`)
3. Production PostgreSQL (`DATABASE_URL=postgresql://...`)
"""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Iterator

from sqlalchemy import bindparam, create_engine, event, text
from sqlalchemy.engine import Connection, make_url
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


logger = logging.getLogger(__name__)

# Deterministic 64-bit signed integer key for PostgreSQL transaction-level advisory lock.
_PG_INIT_LOCK_ID = 84729103456129384


def _find_orphaned_pg_types(conn: Connection) -> list[tuple[str, str, str]]:
    """
    Detect PostgreSQL types in the active schema that collide with ORM table names
    (or their implicit array types) without an actual table/view relation in pg_class.

    Returns a list of (schema_name, type_name, typtype) tuples without modifying anything.
    """
    table_names = set(Base.metadata.tables.keys())
    if not table_names:
        return []

    existing_relations = set(
        conn.execute(
            text(
                """
                SELECT c.relname
                FROM pg_catalog.pg_class c
                JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = COALESCE(current_schema(), 'public')
                  AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
                """
            )
        ).scalars()
    )

    candidate_names = sorted(table_names | {f"_{name}" for name in table_names})
    type_rows = conn.execute(
        text(
            """
            SELECT n.nspname, t.typname, t.typtype
            FROM pg_catalog.pg_type t
            JOIN pg_catalog.pg_namespace n ON n.oid = t.typnamespace
            WHERE n.nspname = COALESCE(current_schema(), 'public')
              AND t.typname IN :candidate_names
            ORDER BY t.typname
            """
        ).bindparams(bindparam("candidate_names", expanding=True)),
        {"candidate_names": candidate_names},
    ).all()

    orphaned: list[tuple[str, str, str]] = []
    for schema_name, type_name, type_kind in type_rows:
        expected_table = (
            type_name[1:]
            if type_name.startswith("_") and type_name[1:] in table_names
            else type_name
        )
        if expected_table not in existing_relations:
            orphaned.append((schema_name, type_name, str(type_kind)))

    return orphaned


def init_db() -> None:
    """
    Create all database tables if they do not exist and seed the master `badges` catalog.
    Uses a PostgreSQL transaction-level advisory lock on the same connection as
    `create_all` so concurrent Streamlit startup processes cannot race on DDL.
    """
    from crud import seed_badges

    with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.execute(
                text("SELECT pg_advisory_xact_lock(:lock_id)"),
                {"lock_id": _PG_INIT_LOCK_ID},
            )
            orphaned_types = _find_orphaned_pg_types(conn)
            if orphaned_types:
                formatted = ", ".join(
                    f"{schema}.{name} (typtype={typtype})"
                    for schema, name, typtype in orphaned_types
                )
                message = (
                    "Orphaned PostgreSQL type(s) detected without a matching table: "
                    f"{formatted}. Refusing to drop existing database objects automatically; "
                    "please inspect pg_catalog.pg_type and pg_catalog.pg_class manually."
                )
                logger.error(message)
                raise RuntimeError(message)

        Base.metadata.create_all(bind=conn)
        with Session(bind=conn, autoflush=False, expire_on_commit=False) as session:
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
