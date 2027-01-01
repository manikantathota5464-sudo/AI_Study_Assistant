"""
services/gamification.py - Real points (rewards table), local-date streaks (streaks table),
daily goals (daily_goals table), and unlocked badges (badges + user_badges tables).
"""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import config
import crud
from models import (
    DailyGoal,
    Note,
    QuizAttempt,
    StudySession,
    StudyTask,
    User,
    VisualArtifact,
)
from services.auth_service import get_user_local_date


def get_total_points(session: Session, user_id: int) -> int:
    """Sum all earned points from the `rewards` table."""
    return crud.get_total_reward_points(session, user_id)


def calculate_streaks(session: Session, user_id: int, today: date | None = None) -> dict:
    """
    Calculate accurate daily, weekly, and longest streaks using distinct local dates
    from the `daily_goals` table, and persist the summary in the `streaks` table.
    """
    user = session.get(User, user_id)
    ref_today = today or get_user_local_date(user.timezone if user else None)

    active_dates = crud.get_active_dates_for_user(session, user_id)
    if not active_dates:
        crud.update_streak_record(session, user_id, 0, 0, None)
        return {
            "current_streak": 0,
            "longest_streak": 0,
            "weekly_active_days": 0,
            "total_active_days": 0,
            "active_dates": [],
            "studied_today": False,
        }

    # Longest consecutive calendar-day run
    longest = 1
    run = 1
    for i in range(1, len(active_dates)):
        if (active_dates[i] - active_dates[i - 1]).days == 1:
            run += 1
            longest = max(longest, run)
        else:
            run = 1

    # Current streak ending today (or yesterday if not studied yet today)
    date_set = set(active_dates)
    studied_today = ref_today in date_set
    cursor = ref_today if studied_today else (ref_today - timedelta(days=1))
    current = 0
    while cursor in date_set:
        current += 1
        cursor -= timedelta(days=1)

    # Persist real streak numbers in the `streaks` table
    crud.update_streak_record(session, user_id, current, longest, active_dates[-1])

    week_start = ref_today - timedelta(days=ref_today.weekday())
    week_end = week_start + timedelta(days=6)
    weekly_active = sum(1 for d in active_dates if week_start <= d <= week_end)

    return {
        "current_streak": current,
        "longest_streak": longest,
        "weekly_active_days": weekly_active,
        "total_active_days": len(active_dates),
        "active_dates": active_dates,
        "studied_today": studied_today,
    }


def _try_unlock(session: Session, user_id: int, badge_code: str, celebrations: list[str]) -> None:
    badge = crud.unlock_user_badge(session, user_id, badge_code)
    if badge:
        celebrations.append(
            f"{badge.icon} Badge unlocked: **{badge.title}** (Gift: {badge.gift_icon} {badge.gift})"
        )


def evaluate_and_unlock_badges(
    session: Session,
    user_id: int,
    today: date | None = None,
    celebrations: list[str] | None = None,
) -> list[str]:
    """Check every milestone against real DB rows and unlock newly earned badges."""
    notes_list = celebrations if celebrations is not None else []
    user = session.get(User, user_id)
    ref_today = today or get_user_local_date(user.timezone if user else None)

    quiz_count = session.scalar(
        select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user_id)
    ) or 0
    perfect_count = session.scalar(
        select(func.count(QuizAttempt.id)).where(
            QuizAttempt.user_id == user_id, QuizAttempt.percentage >= 99.99
        )
    ) or 0
    notes_count = session.scalar(
        select(func.count(Note.id)).where(Note.user_id == user_id)
    ) or 0
    completed_tasks = session.scalar(
        select(func.count(StudyTask.id)).where(
            StudyTask.user_id == user_id, StudyTask.status == "Completed"
        )
    ) or 0
    visuals_count = session.scalar(
        select(func.count(VisualArtifact.id)).where(VisualArtifact.user_id == user_id)
    ) or 0
    qa_sessions = session.scalar(
        select(func.count(StudySession.id)).where(
            StudySession.user_id == user_id, StudySession.activity_type == "qa"
        )
    ) or 0
    goal_days = session.scalar(
        select(func.count(DailyGoal.id)).where(
            DailyGoal.user_id == user_id, DailyGoal.daily_goal_awarded.is_(True)
        )
    ) or 0

    points = get_total_points(session, user_id)
    streaks = calculate_streaks(session, user_id, today=ref_today)
    longest_streak = streaks["longest_streak"]

    if quiz_count >= 1:
        _try_unlock(session, user_id, "first_quiz", notes_list)
    if notes_count >= 1:
        _try_unlock(session, user_id, "first_notes", notes_list)
    if longest_streak >= 3:
        _try_unlock(session, user_id, "streak_3", notes_list)
    if longest_streak >= 7:
        _try_unlock(session, user_id, "streak_7", notes_list)
    if longest_streak >= 30:
        _try_unlock(session, user_id, "streak_30", notes_list)
    if perfect_count >= 1:
        _try_unlock(session, user_id, "perfect_score", notes_list)
    if completed_tasks >= 10 or points >= 500:
        _try_unlock(session, user_id, "study_champion", notes_list)
    if notes_count >= 1 and quiz_count >= 1 and (visuals_count >= 1 or qa_sessions >= 1):
        _try_unlock(session, user_id, "knowledge_explorer", notes_list)
    if goal_days >= 1:
        _try_unlock(session, user_id, "daily_goal_achiever", notes_list)

    session.flush()
    return notes_list


def record_learning_activity(
    session: Session,
    user_id: int,
    activity_type: str,
    subject: str,
    minutes: int,
    points_key: str | None = None,
    bonus_points: int = 0,
    description: str = "Completed a learning activity",
    topic: str = "",
    activity_date: date | None = None,
) -> list[str]:
    """
    Log a study session, update daily_goals (once per day!), update streaks table,
    record rewards points, and unlock newly earned badges.
    """
    user = session.get(User, user_id)
    if not user:
        return []

    ref_date = activity_date or get_user_local_date(user.timezone)
    celebrations: list[str] = []

    # 1. Insert study_sessions row
    crud.create_study_session_record(
        session=session,
        user_id=user_id,
        subject=subject or "General",
        topic=topic[:200],
        minutes=max(0, int(minutes)),
        activity_type=activity_type,
        session_date=ref_date,
    )

    # 2. Upsert single daily_goals row for (user_id, ref_date)
    daily = crud.get_or_create_daily_goal(session, user_id, ref_date, target_minutes=user.daily_goal_minutes)
    daily.target_minutes = user.daily_goal_minutes
    daily.minutes_studied += max(0, int(minutes))
    daily.actions_count += 1
    session.flush()

    # 3. Record primary reward points
    base_points = config.POINTS_CONFIG.get(points_key, 0) if points_key else 0
    total_awarded = base_points + max(0, int(bonus_points))
    if total_awarded > 0:
        crud.create_reward_record(session, user_id, points_key or activity_type, total_awarded, description, ref_date)

    # 4. Update streaks table & award streak bonus strictly ONCE per local calendar day
    actual_today = get_user_local_date(user.timezone)
    streaks = calculate_streaks(session, user_id, today=max(actual_today, ref_date))
    if not daily.streak_bonus_awarded:
        daily.streak_bonus_awarded = True
        crud.create_reward_record(
            session,
            user_id,
            "streak_daily_bonus",
            config.POINTS_CONFIG["streak_daily_bonus"],
            f"Daily learning streak check-in ({streaks['current_streak']}-day streak)",
            ref_date,
        )
        if streaks["current_streak"] in (3, 7, 14, 30):
            celebrations.append(
                f"🔥 Amazing! You maintained a **{streaks['current_streak']}-day learning streak**!"
            )

    # 5. Award daily goal bonus strictly ONCE when minutes reach target
    if not daily.daily_goal_awarded and daily.minutes_studied >= user.daily_goal_minutes:
        daily.daily_goal_awarded = True
        crud.create_reward_record(
            session,
            user_id,
            "daily_goal_bonus",
            config.POINTS_CONFIG["daily_goal_bonus"],
            f"Reached daily goal of {user.daily_goal_minutes} minutes!",
            ref_date,
        )
        celebrations.append("🎉 Fantastic! You completed today's study goal!")

    session.flush()
    evaluate_and_unlock_badges(session, user_id, today=max(actual_today, ref_date), celebrations=celebrations)
    return celebrations


def get_rewards_summary(session: Session, user_id: int) -> dict:
    """Return complete real rewards, streaks, unlocked badges (from DB tables), and recent points."""
    user = session.get(User, user_id)
    today = get_user_local_date(user.timezone if user else None)

    streaks = calculate_streaks(session, user_id, today=today)
    total_points = get_total_points(session, user_id)

    all_badges = crud.get_all_badges(session)
    unlocked_rows = crud.get_user_badges(session, user_id)
    unlocked_map = {row.badge_code: row.unlocked_at for row in unlocked_rows}

    badges = []
    for item in all_badges:
        unlocked_at = unlocked_map.get(item.code)
        badges.append(
            {
                "id": item.id,
                "code": item.code,
                "title": item.title,
                "icon": item.icon,
                "description": item.description,
                "gift": item.gift,
                "gift_icon": item.gift_icon,
                "unlocked": unlocked_at is not None,
                "unlocked_at": unlocked_at,
            }
        )

    recent_events = crud.get_rewards_for_user(session, user_id, limit=15)
    today_goal = session.scalar(
        select(DailyGoal).where(DailyGoal.user_id == user_id, DailyGoal.goal_date == today)
    )
    minutes_today = today_goal.minutes_studied if today_goal else 0
    goal_minutes = user.daily_goal_minutes if user else 60

    return {
        "total_points": total_points,
        "streaks": streaks,
        "badges": badges,
        "unlocked_count": len(unlocked_map),
        "total_badges": len(all_badges),
        "recent_events": recent_events,
        "minutes_today": minutes_today,
        "goal_minutes": goal_minutes,
        "goal_percent": min(100, int((minutes_today / goal_minutes) * 100)) if goal_minutes > 0 else 0,
        "today": today,
    }
