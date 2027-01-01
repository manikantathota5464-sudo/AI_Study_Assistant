"""
services/planner_service.py - Full CRUD and analytics for Study Planner tasks,
exam countdowns, study sessions, and 3D progress datasets.
"""

from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

import crud
from models import ExamEvent, StudySession, StudyTask, User
from services.auth_service import get_user_local_date
from services.gamification import record_learning_activity


def create_task(
    session: Session,
    user_id: int,
    title: str,
    subject: str,
    topic: str = "",
    scheduled_date: date | None = None,
    time_slot: str = "09:00 AM - 10:00 AM",
    planned_minutes: int = 60,
    priority: str = "Medium",
    deadline_date: date | None = None,
    notes: str = "",
) -> tuple[bool, str, StudyTask | None]:
    """Create and persist a new study planner task."""
    clean_title = title.strip()
    clean_subject = subject.strip() or "General"
    if not clean_title:
        return (False, "Task title cannot be empty.", None)

    user = session.get(User, user_id)
    today = get_user_local_date(user.timezone if user else None)

    task = StudyTask(
        user_id=user_id,
        title=clean_title,
        subject=clean_subject,
        topic=topic.strip(),
        scheduled_date=scheduled_date or today,
        time_slot=time_slot.strip() or "Flexible",
        planned_minutes=max(5, min(600, int(planned_minutes))),
        actual_minutes=0,
        priority=priority if priority in ("Low", "Medium", "High") else "Medium",
        status="Pending",
        progress_percent=0,
        deadline_date=deadline_date,
        notes=notes.strip(),
    )
    session.add(task)
    session.flush()
    return (True, f"Task **{clean_title}** added to your planner!", task)


def list_tasks(
    session: Session,
    user_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    subject: str | None = None,
    status: str | None = None,
) -> list[StudyTask]:
    """List user's planner tasks with optional filters."""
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


def update_task(
    session: Session,
    user_id: int,
    task_id: int,
    title: str | None = None,
    subject: str | None = None,
    topic: str | None = None,
    scheduled_date: date | None = None,
    time_slot: str | None = None,
    planned_minutes: int | None = None,
    actual_minutes: int | None = None,
    priority: str | None = None,
    status: str | None = None,
    progress_percent: int | None = None,
    deadline_date: date | None = None,
    notes: str | None = None,
) -> tuple[bool, str, list[str]]:
    """Update task fields and award points/streak when newly completed."""
    task = session.scalar(
        select(StudyTask).where(StudyTask.id == task_id, StudyTask.user_id == user_id)
    )
    if not task:
        return (False, "Task not found.", [])

    was_completed = task.status == "Completed"
    celebrations: list[str] = []

    if title is not None:
        if not title.strip():
            return (False, "Task title cannot be empty.", [])
        task.title = title.strip()
    if subject is not None:
        task.subject = subject.strip() or task.subject
    if topic is not None:
        task.topic = topic.strip()
    if scheduled_date is not None:
        task.scheduled_date = scheduled_date
    if time_slot is not None:
        task.time_slot = time_slot.strip() or task.time_slot
    if planned_minutes is not None:
        task.planned_minutes = max(5, min(600, int(planned_minutes)))
    if actual_minutes is not None:
        task.actual_minutes = max(0, min(1440, int(actual_minutes)))
    if priority in ("Low", "Medium", "High"):
        task.priority = priority
    if progress_percent is not None:
        task.progress_percent = max(0, min(100, int(progress_percent)))
    if deadline_date is not None:
        task.deadline_date = deadline_date
    if notes is not None:
        task.notes = notes.strip()
    if status in ("Pending", "In Progress", "Completed"):
        task.status = status
        if status == "Completed":
            task.progress_percent = 100
            if task.actual_minutes == 0:
                task.actual_minutes = task.planned_minutes
            if not task.completed_at:
                task.completed_at = datetime.now()
        elif status == "Pending":
            task.completed_at = None

    session.flush()

    if task.status == "Completed" and not was_completed:
        celebrations = record_learning_activity(
            session=session,
            user_id=user_id,
            activity_type="study",
            subject=task.subject,
            topic=task.topic or task.title,
            minutes=task.actual_minutes or task.planned_minutes,
            points_key="task_completed",
            description=f"Completed task: {task.title}",
        )
        celebrations.insert(0, f"✅ Task completed: **{task.title}** (+20 points!)")

    return (True, "Task updated successfully!", celebrations)


def complete_task(session: Session, user_id: int, task_id: int) -> tuple[bool, str, list[str]]:
    """Mark a task as Completed and trigger rewards/streaks."""
    return update_task(session, user_id, task_id, status="Completed", progress_percent=100)


def delete_task(session: Session, user_id: int, task_id: int) -> tuple[bool, str]:
    """Delete a task permanently from the database."""
    task = session.scalar(
        select(StudyTask).where(StudyTask.id == task_id, StudyTask.user_id == user_id)
    )
    if not task:
        return (False, "Task not found.")
    session.delete(task)
    session.flush()
    return (True, "Task deleted.")


def add_exam(
    session: Session,
    user_id: int,
    title: str,
    subject: str,
    exam_date: date,
    target_score: int = 90,
) -> tuple[bool, str, ExamEvent | None]:
    """Save an upcoming exam for the countdown tracker."""
    if not title.strip() or not subject.strip():
        return (False, "Please enter both an exam title and subject.", None)
    exam = ExamEvent(
        user_id=user_id,
        title=title.strip(),
        subject=subject.strip(),
        exam_date=exam_date,
        target_score=max(1, min(100, int(target_score))),
    )
    session.add(exam)
    session.flush()
    return (True, f"Exam **{exam.title}** added!", exam)


def list_exams(session: Session, user_id: int) -> list[ExamEvent]:
    """Return all saved exams ordered by date."""
    return list(
        session.scalars(
            select(ExamEvent)
            .where(ExamEvent.user_id == user_id)
            .order_by(ExamEvent.exam_date.asc())
        ).all()
    )


def delete_exam(session: Session, user_id: int, exam_id: int) -> tuple[bool, str]:
    """Delete a saved exam."""
    exam = session.scalar(
        select(ExamEvent).where(ExamEvent.id == exam_id, ExamEvent.user_id == user_id)
    )
    if not exam:
        return (False, "Exam not found.")
    session.delete(exam)
    session.flush()
    return (True, "Exam removed.")


def log_manual_study_session(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    minutes: int,
) -> tuple[bool, str, list[str]]:
    """Log a focused study session manually to track hours and streak."""
    clean_minutes = int(minutes)
    if clean_minutes < 1 or clean_minutes > 720:
        return (False, "Study duration must be between 1 and 720 minutes.", [])
    celebrations = record_learning_activity(
        session=session,
        user_id=user_id,
        activity_type="study",
        subject=subject.strip() or "General",
        topic=topic.strip(),
        minutes=clean_minutes,
        points_key=None,
        bonus_points=max(5, clean_minutes // 5),
        description=f"Logged {clean_minutes} min study session ({subject})",
    )
    return (True, f"Logged {clean_minutes} minutes for **{subject}**!", celebrations)


def get_planner_summary(session: Session, user_id: int, today: date | None = None) -> dict:
    """Compute real task completion stats, upcoming deadlines, and exam countdowns."""
    user = session.get(User, user_id)
    ref_today = today or get_user_local_date(user.timezone if user else None)

    tasks = list_tasks(session, user_id)
    total = len(tasks)
    completed = sum(1 for t in tasks if t.status == "Completed")
    in_progress = sum(1 for t in tasks if t.status == "In Progress")
    completion_pct = round((completed / total) * 100, 1) if total > 0 else 0.0

    # Upcoming deadlines within the next 14 days (incomplete only)
    upcoming_deadlines = [
        t for t in tasks
        if t.status != "Completed" and t.deadline_date and ref_today <= t.deadline_date <= ref_today + timedelta(days=14)
    ]
    upcoming_deadlines.sort(key=lambda t: t.deadline_date)

    # Exams with countdown days
    exams = list_exams(session, user_id)
    exam_cards = [
        {
            "id": e.id,
            "title": e.title,
            "subject": e.subject,
            "exam_date": e.exam_date,
            "target_score": e.target_score,
            "days_left": (e.exam_date - ref_today).days,
        }
        for e in exams
    ]

    # Subject-wise progress aggregation for 2D/3D visualizations
    subject_stats: dict[str, dict] = {}
    for t in tasks:
        entry = subject_stats.setdefault(
            t.subject,
            {"subject": t.subject, "total_tasks": 0, "completed_tasks": 0, "planned_min": 0, "actual_min": 0, "avg_progress": 0},
        )
        entry["total_tasks"] += 1
        if t.status == "Completed":
            entry["completed_tasks"] += 1
        entry["planned_min"] += t.planned_minutes
        entry["actual_min"] += t.actual_minutes
        entry["avg_progress"] += t.progress_percent

    subject_rows = []
    for entry in subject_stats.values():
        entry["avg_progress"] = round(entry["avg_progress"] / entry["total_tasks"], 1) if entry["total_tasks"] else 0.0
        subject_rows.append(entry)

    # Recent 14-day study sessions for 3D subject x date x minutes view
    since_date = ref_today - timedelta(days=13)
    sessions = session.scalars(
        select(StudySession).where(
            StudySession.user_id == user_id,
            StudySession.session_date >= since_date,
        )
    ).all()

    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "in_progress_tasks": in_progress,
        "completion_percent": completion_pct,
        "upcoming_deadlines": upcoming_deadlines,
        "exams": exam_cards,
        "subject_rows": subject_rows,
        "recent_sessions": list(sessions),
        "today": ref_today,
    }
