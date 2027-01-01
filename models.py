"""
models.py - SQLAlchemy ORM models defining all 12 core SQLite database tables
(plus helper tables for Ask AI chat history, exams, and visual studio artifacts).

Core 12 tables:
    1.  users          - Student accounts, login credentials, and profile preferences
    2.  notes          - AI-generated study notes and saved content
    3.  quizzes        - Saved quiz definitions, questions, answers, and marks
    4.  quiz_attempts  - Completed quiz attempts, scores, and breakdowns
    5.  study_tasks    - Daily and weekly study planner tasks
    6.  study_sessions - Study hours and learning activity history
    7.  streaks        - Current and longest daily learning streaks per user
    8.  rewards        - Student points and rewards ledger
    9.  badges         - Catalog of available achievements and virtual gifts
    10. user_badges    - Badges actually unlocked by each student
    11. daily_goals    - Daily learning goals & progress (one row per user per local day)
    12. downloads      - History of downloaded notes (PDF, DOCX, TXT, Markdown)
"""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Shared base class for all SQLAlchemy ORM models."""


# ---------------------------------------------------------------------------
# 1. users
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    daily_goal_minutes = Column(Integer, nullable=False, default=60)
    timezone = Column(String(64), nullable=False, default="Local System")
    animations_enabled = Column(Boolean, nullable=False, default=True)
    default_subject = Column(String(100), nullable=False, default="Computer Science")
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    # Relationships (one student owns many records)
    notes = relationship("Note", back_populates="user", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="user", cascade="all, delete-orphan")
    quiz_attempts = relationship("QuizAttempt", back_populates="user", cascade="all, delete-orphan")
    study_tasks = relationship("StudyTask", back_populates="user", cascade="all, delete-orphan")
    study_sessions = relationship("StudySession", back_populates="user", cascade="all, delete-orphan")
    streak = relationship("Streak", back_populates="user", uselist=False, cascade="all, delete-orphan")
    rewards = relationship("Reward", back_populates="user", cascade="all, delete-orphan")
    user_badges = relationship("UserBadge", back_populates="user", cascade="all, delete-orphan")
    daily_goals = relationship("DailyGoal", back_populates="user", cascade="all, delete-orphan")
    downloads = relationship("Download", back_populates="user", cascade="all, delete-orphan")
    exam_events = relationship("ExamEvent", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")
    visual_artifacts = relationship("VisualArtifact", back_populates="user", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# 2. notes
# ---------------------------------------------------------------------------
class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False, default="General")
    topic = Column(String(200), nullable=False)
    title = Column(String(250), nullable=False)
    content_json = Column(Text, nullable=False)
    markdown_content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="notes")
    downloads = relationship("Download", back_populates="note", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# 3. quizzes
# ---------------------------------------------------------------------------
class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False, default="General")
    topic = Column(String(200), nullable=False)
    difficulty = Column(String(20), nullable=False, default="Medium")
    question_count = Column(Integer, nullable=False)
    marks_per_question = Column(Float, nullable=False, default=1.0)
    questions_json = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="quizzes")
    attempts = relationship("QuizAttempt", back_populates="quiz", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# 4. quiz_attempts
# ---------------------------------------------------------------------------
class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False, default="General")
    topic = Column(String(200), nullable=False)
    difficulty = Column(String(20), nullable=False, default="Medium")
    question_count = Column(Integer, nullable=False)
    total_marks = Column(Float, nullable=False)
    marks_obtained = Column(Float, nullable=False)
    percentage = Column(Float, nullable=False)
    correct_count = Column(Integer, nullable=False)
    incorrect_count = Column(Integer, nullable=False)
    unanswered_count = Column(Integer, nullable=False, default=0)
    negative_marking_enabled = Column(Boolean, nullable=False, default=False)
    negative_mark_value = Column(Float, nullable=False, default=0.0)
    duration_seconds = Column(Integer, nullable=False, default=0)
    questions_json = Column(Text, nullable=False)
    answers_json = Column(Text, nullable=False)
    topic_breakdown_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="quiz_attempts")
    quiz = relationship("Quiz", back_populates="attempts")


# ---------------------------------------------------------------------------
# 5. study_tasks
# ---------------------------------------------------------------------------
class StudyTask(Base):
    __tablename__ = "study_tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False)
    topic = Column(String(200), nullable=False, default="")
    title = Column(String(250), nullable=False)
    scheduled_date = Column(Date, nullable=False, default=date.today)
    time_slot = Column(String(80), nullable=False, default="09:00 AM - 10:00 AM")
    planned_minutes = Column(Integer, nullable=False, default=60)
    actual_minutes = Column(Integer, nullable=False, default=0)
    priority = Column(String(20), nullable=False, default="Medium")
    status = Column(String(20), nullable=False, default="Pending")
    progress_percent = Column(Integer, nullable=False, default=0)
    deadline_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=False, default="")
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="study_tasks")


# ---------------------------------------------------------------------------
# 6. study_sessions
# ---------------------------------------------------------------------------
class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False)
    topic = Column(String(200), nullable=False, default="")
    minutes = Column(Integer, nullable=False)
    activity_type = Column(String(50), nullable=False, default="study")
    session_date = Column(Date, nullable=False, default=date.today)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="study_sessions")


# ---------------------------------------------------------------------------
# 7. streaks (one summary row per student)
# ---------------------------------------------------------------------------
class Streak(Base):
    __tablename__ = "streaks"
    __table_args__ = (UniqueConstraint("user_id", name="uq_streak_user"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    current_streak = Column(Integer, nullable=False, default=0)
    longest_streak = Column(Integer, nullable=False, default=0)
    last_active_date = Column(Date, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    user = relationship("User", back_populates="streak")


# ---------------------------------------------------------------------------
# 8. rewards (points ledger)
# ---------------------------------------------------------------------------
class Reward(Base):
    __tablename__ = "rewards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(60), nullable=False)
    points = Column(Integer, nullable=False)
    description = Column(String(255), nullable=False)
    event_date = Column(Date, nullable=False, default=date.today)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="rewards")


# ---------------------------------------------------------------------------
# 9. badges (master catalog of available achievements)
# ---------------------------------------------------------------------------
class Badge(Base):
    __tablename__ = "badges"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(60), unique=True, nullable=False, index=True)
    title = Column(String(120), nullable=False)
    icon = Column(String(16), nullable=False, default="🏅")
    description = Column(String(255), nullable=False)
    gift = Column(String(120), nullable=False)
    gift_icon = Column(String(16), nullable=False, default="🎁")

    user_badges = relationship("UserBadge", back_populates="badge", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# 10. user_badges (many-to-many join between users and badges)
# ---------------------------------------------------------------------------
class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    badge_id = Column(Integer, ForeignKey("badges.id", ondelete="CASCADE"), nullable=False, index=True)
    badge_code = Column(String(60), nullable=False)
    unlocked_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="user_badges")
    badge = relationship("Badge", back_populates="user_badges")


# ---------------------------------------------------------------------------
# 11. daily_goals (one row per student per local calendar date)
# ---------------------------------------------------------------------------
class DailyGoal(Base):
    __tablename__ = "daily_goals"
    __table_args__ = (UniqueConstraint("user_id", "goal_date", name="uq_user_goal_date"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    goal_date = Column(Date, nullable=False, index=True)
    target_minutes = Column(Integer, nullable=False, default=60)
    minutes_studied = Column(Integer, nullable=False, default=0)
    actions_count = Column(Integer, nullable=False, default=0)
    daily_goal_awarded = Column(Boolean, nullable=False, default=False)
    streak_bonus_awarded = Column(Boolean, nullable=False, default=False)

    user = relationship("User", back_populates="daily_goals")


# ---------------------------------------------------------------------------
# 12. downloads (download history linked to users & notes)
# ---------------------------------------------------------------------------
class Download(Base):
    __tablename__ = "downloads"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    note_id = Column(Integer, ForeignKey("notes.id", ondelete="CASCADE"), nullable=False, index=True)
    file_format = Column(String(20), nullable=False)
    downloaded_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="downloads")
    note = relationship("Note", back_populates="downloads")


# ---------------------------------------------------------------------------
# Additional helper tables used by Study Planner, Ask AI & Visual Studio
# ---------------------------------------------------------------------------
class ExamEvent(Base):
    __tablename__ = "exam_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False)
    title = Column(String(200), nullable=False)
    exam_date = Column(Date, nullable=False)
    target_score = Column(Integer, nullable=False, default=90)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="exam_events")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    tool_key = Column(String(40), nullable=True)
    tool_name = Column(String(100), nullable=True)
    reason = Column(Text, nullable=True)
    data_json = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="chat_messages")


class VisualArtifact(Base):
    __tablename__ = "visual_artifacts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False)
    topic = Column(String(200), nullable=False)
    visual_type = Column(String(60), nullable=False)
    content_json = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    user = relationship("User", back_populates="visual_artifacts")


# Backward-compatible aliases so existing imports keep working cleanly
StudyNote = Note
NoteDownload = Download
PointEvent = Reward
DailyActivity = DailyGoal
