"""
services/auth_service.py - Real user accounts, password hashing, and local date helpers.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

import crud
from models import User


def get_user_local_date(user_timezone: str | None = None) -> date:
    """
    Return the user's current local calendar date.
    Falls back safely to the machine's local calendar date if tzdata is missing.
    """
    tz_name = (user_timezone or "").strip()
    if tz_name and tz_name != "Local System":
        try:
            return datetime.now(ZoneInfo(tz_name)).date()
        except (ZoneInfoNotFoundError, KeyError, ValueError):
            pass
    return date.today()


def hash_password(plain_password: str) -> str:
    """Securely hash a password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_user(
    session: Session,
    username: str,
    full_name: str,
    password: str,
    email: str | None = None,
    daily_goal_minutes: int = 60,
    timezone: str = "Local System",
    default_subject: str = "Computer Science",
) -> tuple[bool, str, User | None]:
    """Register a new student account in SQLite."""
    clean_username = username.strip().lower()
    clean_name = full_name.strip()
    clean_email = email.strip().lower() if email and email.strip() else None

    if len(clean_username) < 3 or " " in clean_username:
        return (False, "Username must be at least 3 characters with no spaces.", None)
    if not clean_name:
        return (False, "Please enter your full name.", None)
    if len(password) < 4:
        return (False, "Password must be at least 4 characters long.", None)

    existing = crud.get_user_by_username(session, clean_username)
    if existing:
        return (False, f"Username `{clean_username}` is already taken.", None)

    if clean_email:
        existing_email = crud.get_user_by_email(session, clean_email)
        if existing_email:
            return (False, "That email address is already registered.", None)

    user = crud.create_user_record(
        session=session,
        username=clean_username,
        full_name=clean_name,
        email=clean_email,
        password_hash=hash_password(password),
        daily_goal_minutes=max(15, min(600, int(daily_goal_minutes))),
        timezone=timezone,
        default_subject=default_subject.strip() or "Computer Science",
    )
    return (True, "Account created successfully!", user)


def authenticate_user(session: Session, username: str, password: str) -> tuple[bool, str, User | None]:
    """Log in an existing student account."""
    clean_username = username.strip().lower()
    if not clean_username or not password:
        return (False, "Please enter both username and password.", None)

    user = session.scalar(select(User).where(User.username == clean_username))
    if not user or not verify_password(password, user.password_hash):
        return (False, "Invalid username or password.", None)

    return (True, f"Welcome back, {user.full_name}!", user)


def get_user_by_id(session: Session, user_id: int) -> User | None:
    """Fetch a user by ID."""
    return session.get(User, user_id)


def list_users_count(session: Session) -> int:
    """Return total number of registered accounts."""
    return len(session.scalars(select(User.id)).all())


def update_user_settings(
    session: Session,
    user_id: int,
    full_name: str,
    daily_goal_minutes: int,
    timezone: str,
    animations_enabled: bool,
    default_subject: str,
) -> tuple[bool, str]:
    """Update user profile and study preferences."""
    user = session.get(User, user_id)
    if not user:
        return (False, "User account not found.")

    if not full_name.strip():
        return (False, "Full name cannot be empty.")

    user.full_name = full_name.strip()
    user.daily_goal_minutes = max(15, min(600, int(daily_goal_minutes)))
    user.timezone = timezone or "Local System"
    user.animations_enabled = bool(animations_enabled)
    user.default_subject = default_subject.strip() or "General"
    session.flush()
    return (True, "Settings saved successfully!")
