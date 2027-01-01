"""
crud.py - Clean, reusable CRUD operations for all 12 SQLite tables.

Every read/update/delete function checks `user_id` strictly so one student
can never view, edit, or delete another student's data.
"""

from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import config
from models import (
    Badge,
    DailyGoal,
    Download,
    Note,
    Quiz,
    QuizAttempt,
    Reward,
    Streak,
    StudySession,
    StudyTask,
    User,
    UserBadge,
)


# ---------------------------------------------------------------------------
# 1. Users CRUD
# ---------------------------------------------------------------------------
def create_user_record(
    session: Session,
    username: str,
    full_name: str,
    password_hash: str,
    email: str | None = None,
    daily_goal_minutes: int = 60,
    timezone: str = "Local System",
    default_subject: str = "Computer Science",
) -> User:
    user = User(
        username=username,
        full_name=full_name,
        email=email,
        password_hash=password_hash,
        daily_goal_minutes=daily_goal_minutes,
        timezone=timezone,
        animations_enabled=True,
        default_subject=default_subject,
    )
    session.add(user)
    session.flush()
    return user


def get_user_by_username(session: Session, username: str) -> User | None:
    return session.scalar(select(User).where(User.username == username.strip().lower()))


def get_user_by_email(session: Session, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email.strip().lower()))


def get_user_by_id(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


# ---------------------------------------------------------------------------
# 2. Notes CRUD
# ---------------------------------------------------------------------------
def create_note_record(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    title: str,
    content_json: str,
    markdown_content: str,
) -> Note:
    note = Note(
        user_id=user_id,
        subject=subject,
        topic=topic,
        title=title,
        content_json=content_json,
        markdown_content=markdown_content,
    )
    session.add(note)
    session.flush()
    return note


def get_notes_for_user(session: Session, user_id: int, limit: int = 50) -> list[Note]:
    return list(
        session.scalars(
            select(Note)
            .where(Note.user_id == user_id)
            .order_by(Note.created_at.desc())
            .limit(limit)
        ).all()
    )


def get_note_by_id(session: Session, user_id: int, note_id: int) -> Note | None:
    return session.scalar(select(Note).where(Note.id == note_id, Note.user_id == user_id))


def delete_note_record(session: Session, user_id: int, note_id: int) -> bool:
    note = get_note_by_id(session, user_id, note_id)
    if not note:
        return False
    session.delete(note)
    session.flush()
    return True


# ---------------------------------------------------------------------------
# 3. Quizzes CRUD
# ---------------------------------------------------------------------------
def create_quiz_record(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    difficulty: str,
    question_count: int,
    marks_per_question: float,
    questions_json: str,
) -> Quiz:
    quiz = Quiz(
        user_id=user_id,
        subject=subject,
        topic=topic,
        difficulty=difficulty,
        question_count=question_count,
        marks_per_question=marks_per_question,
        questions_json=questions_json,
    )
    session.add(quiz)
    session.flush()
    return quiz


def get_quizzes_for_user(session: Session, user_id: int, limit: int = 50) -> list[Quiz]:
    return list(
        session.scalars(
            select(Quiz)
            .where(Quiz.user_id == user_id)
            .order_by(Quiz.created_at.desc())
            .limit(limit)
        ).all()
    )


def get_quiz_by_id(session: Session, user_id: int, quiz_id: int) -> Quiz | None:
    return session.scalar(select(Quiz).where(Quiz.id == quiz_id, Quiz.user_id == user_id))


# ---------------------------------------------------------------------------
# 4. Quiz Attempts CRUD
# ---------------------------------------------------------------------------
def create_quiz_attempt_record(session: Session, attempt: QuizAttempt) -> QuizAttempt:
    session.add(attempt)
    session.flush()
    return attempt


def get_quiz_attempts_for_user(session: Session, user_id: int, limit: int = 50) -> list[QuizAttempt]:
    return list(
        session.scalars(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.created_at.desc())
            .limit(limit)
        ).all()
    )


# ---------------------------------------------------------------------------
# 5. Study Tasks CRUD
# ---------------------------------------------------------------------------
def create_task_record(session: Session, task: StudyTask) -> StudyTask:
    session.add(task)
    session.flush()
    return task


def get_tasks_for_user(
    session: Session,
    user_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    subject: str | None = None,
    status: str | None = None,
) -> list[StudyTask]:
    query = select(StudyTask).where(StudyTask.user_id == user_id)
    if start_date:
        query = query.where(StudyTask.scheduled_date >= start_date)
    if end_date:
        query = query.where(StudyTask.scheduled_date <= end_date)
    if subject and subject != "All":
        query = query.where(StudyTask.subject == subject)
    if status and status != "All":
        query = query.where(StudyTask.status == status)
    query = query.order_by(StudyTask.scheduled_date.asc(), StudyTask.priority.desc(), StudyTask.id.asc())
    return list(session.scalars(query).all())


def get_task_by_id(session: Session, user_id: int, task_id: int) -> StudyTask | None:
    return session.scalar(select(StudyTask).where(StudyTask.id == task_id, StudyTask.user_id == user_id))


def delete_task_record(session: Session, user_id: int, task_id: int) -> bool:
    task = get_task_by_id(session, user_id, task_id)
    if not task:
        return False
    session.delete(task)
    session.flush()
    return True


# ---------------------------------------------------------------------------
# 6. Study Sessions CRUD
# ---------------------------------------------------------------------------
def create_study_session_record(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    minutes: int,
    activity_type: str,
    session_date: date,
) -> StudySession:
    rec = StudySession(
        user_id=user_id,
        subject=subject,
        topic=topic,
        minutes=minutes,
        activity_type=activity_type,
        session_date=session_date,
    )
    session.add(rec)
    session.flush()
    return rec


def get_study_sessions_for_user(
    session: Session,
    user_id: int,
    since_date: date | None = None,
) -> list[StudySession]:
    query = select(StudySession).where(StudySession.user_id == user_id)
    if since_date:
        query = query.where(StudySession.session_date >= since_date)
    query = query.order_by(StudySession.session_date.asc())
    return list(session.scalars(query).all())


def get_total_study_minutes(session: Session, user_id: int) -> int:
    total = session.scalar(
        select(func.coalesce(func.sum(StudySession.minutes), 0)).where(StudySession.user_id == user_id)
    )
    return int(total or 0)


# ---------------------------------------------------------------------------
# 7. Streaks CRUD
# ---------------------------------------------------------------------------
def get_or_create_streak(session: Session, user_id: int) -> Streak:
    streak = session.scalar(select(Streak).where(Streak.user_id == user_id))
    if not streak:
        streak = Streak(user_id=user_id, current_streak=0, longest_streak=0, last_active_date=None)
        session.add(streak)
        session.flush()
    return streak


def update_streak_record(
    session: Session,
    user_id: int,
    current_streak: int,
    longest_streak: int,
    last_active_date: date | None,
) -> Streak:
    streak = get_or_create_streak(session, user_id)
    streak.current_streak = current_streak
    streak.longest_streak = longest_streak
    streak.last_active_date = last_active_date
    streak.updated_at = datetime.now()
    session.flush()
    return streak


# ---------------------------------------------------------------------------
# 8. Rewards CRUD
# ---------------------------------------------------------------------------
def create_reward_record(
    session: Session,
    user_id: int,
    event_type: str,
    points: int,
    description: str,
    event_date: date,
) -> Reward:
    reward = Reward(
        user_id=user_id,
        event_type=event_type,
        points=int(points),
        description=description[:255],
        event_date=event_date,
    )
    session.add(reward)
    session.flush()
    return reward


def get_rewards_for_user(session: Session, user_id: int, limit: int = 20) -> list[Reward]:
    return list(
        session.scalars(
            select(Reward)
            .where(Reward.user_id == user_id)
            .order_by(Reward.created_at.desc())
            .limit(limit)
        ).all()
    )


def get_total_reward_points(session: Session, user_id: int) -> int:
    total = session.scalar(
        select(func.coalesce(func.sum(Reward.points), 0)).where(Reward.user_id == user_id)
    )
    return int(total or 0)


# ---------------------------------------------------------------------------
# 9. Badges & 10. User Badges CRUD
# ---------------------------------------------------------------------------
def seed_badges(session: Session) -> None:
    """Insert missing badge definitions into the `badges` table without duplicates."""
    existing_codes = set(session.scalars(select(Badge.code)).all())
    for item in config.BADGE_CATALOG:
        if item["code"] not in existing_codes:
            session.add(
                Badge(
                    code=item["code"],
                    title=item["title"],
                    icon=item["icon"],
                    description=item["description"],
                    gift=item["gift"],
                    gift_icon=item["gift_icon"],
                )
            )
    session.flush()


def get_all_badges(session: Session) -> list[Badge]:
    return list(session.scalars(select(Badge).order_by(Badge.id.asc())).all())


def get_badge_by_code(session: Session, badge_code: str) -> Badge | None:
    return session.scalar(select(Badge).where(Badge.code == badge_code))


def get_user_badges(session: Session, user_id: int) -> list[UserBadge]:
    return list(
        session.scalars(
            select(UserBadge)
            .where(UserBadge.user_id == user_id)
            .order_by(UserBadge.unlocked_at.desc())
        ).all()
    )


def unlock_user_badge(session: Session, user_id: int, badge_code: str) -> Badge | None:
    """Unlock a badge strictly once; returns the Badge if newly unlocked, else None."""
    badge = get_badge_by_code(session, badge_code)
    if not badge:
        return None
    existing = session.scalar(
        select(UserBadge).where(UserBadge.user_id == user_id, UserBadge.badge_id == badge.id)
    )
    if existing:
        return None
    session.add(UserBadge(user_id=user_id, badge_id=badge.id, badge_code=badge.code))
    session.flush()
    return badge


# ---------------------------------------------------------------------------
# 11. Daily Goals CRUD
# ---------------------------------------------------------------------------
def get_or_create_daily_goal(
    session: Session,
    user_id: int,
    goal_date: date,
    target_minutes: int = 60,
) -> DailyGoal:
    goal = session.scalar(
        select(DailyGoal).where(DailyGoal.user_id == user_id, DailyGoal.goal_date == goal_date)
    )
    if not goal:
        goal = DailyGoal(
            user_id=user_id,
            goal_date=goal_date,
            target_minutes=target_minutes,
            minutes_studied=0,
            actions_count=0,
            daily_goal_awarded=False,
            streak_bonus_awarded=False,
        )
        session.add(goal)
        session.flush()
    return goal


def get_active_dates_for_user(session: Session, user_id: int) -> list[date]:
    rows = session.scalars(
        select(DailyGoal.goal_date)
        .where(DailyGoal.user_id == user_id)
        .order_by(DailyGoal.goal_date.asc())
    ).all()
    return sorted(set(rows))


# ---------------------------------------------------------------------------
# 12. Downloads CRUD
# ---------------------------------------------------------------------------
def create_download_record(session: Session, user_id: int, note_id: int, file_format: str) -> Download | None:
    """Verify note ownership before recording a download."""
    note = get_note_by_id(session, user_id, note_id)
    if not note:
        return None
    dl = Download(user_id=user_id, note_id=note_id, file_format=file_format.lower().strip())
    session.add(dl)
    session.flush()
    return dl


def get_downloads_for_user(session: Session, user_id: int, limit: int = 30) -> list[Download]:
    return list(
        session.scalars(
            select(Download)
            .where(Download.user_id == user_id)
            .order_by(Download.downloaded_at.desc())
            .limit(limit)
        ).all()
    )


# ---------------------------------------------------------------------------
# Real Dashboard Aggregations (zero fake stats)
# ---------------------------------------------------------------------------
def get_dashboard_stats(session: Session, user_id: int) -> dict:
    total_minutes = get_total_study_minutes(session, user_id)
    quizzes_completed = session.scalar(
        select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user_id)
    ) or 0
    avg_score = session.scalar(
        select(func.avg(QuizAttempt.percentage)).where(QuizAttempt.user_id == user_id)
    )
    notes_count = session.scalar(
        select(func.count(Note.id)).where(Note.user_id == user_id)
    ) or 0
    downloads_count = session.scalar(
        select(func.count(Download.id)).where(Download.user_id == user_id)
    ) or 0
    completed_tasks = session.scalar(
        select(func.count(StudyTask.id)).where(
            StudyTask.user_id == user_id, StudyTask.status == "Completed"
        )
    ) or 0
    total_points = get_total_reward_points(session, user_id)
    unlocked_badges = session.scalar(
        select(func.count(UserBadge.id)).where(UserBadge.user_id == user_id)
    ) or 0
    streak = get_or_create_streak(session, user_id)

    return {
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60.0, 1),
        "quizzes_completed": int(quizzes_completed),
        "average_score": round(float(avg_score), 1) if avg_score is not None else None,
        "notes_generated": int(notes_count),
        "downloads_count": int(downloads_count),
        "completed_tasks": int(completed_tasks),
        "total_points": total_points,
        "unlocked_badges": int(unlocked_badges),
        "current_streak": streak.current_streak,
        "longest_streak": streak.longest_streak,
    }
