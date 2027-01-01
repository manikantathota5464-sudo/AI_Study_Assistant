"""
services/quiz_service.py - Real grading, negative marking, persistence, and analytics for quizzes.
"""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

import config
import crud
from models import QuizAttempt
from services.gamification import record_learning_activity


def normalize_option_set(values: object) -> set[str]:
    """Normalize answers for fair case-insensitive comparison."""
    if isinstance(values, list):
        return {str(v).strip().lower() for v in values if str(v).strip()}
    if values is None:
        return set()
    cleaned = str(values).strip().lower()
    return {cleaned} if cleaned else set()


def grade_quiz(
    questions: list[dict],
    user_answers: dict[int, object],
    marks_per_question: float = 1.0,
    negative_marking_enabled: bool = False,
    negative_mark_value: float = 0.25,
) -> dict:
    """
    Grade MCQ, Multiple-Select, and True/False questions accurately.
    Negative marking is applied ONLY when explicitly enabled AND the question was answered incorrectly.
    """
    total_marks = 0.0
    marks_obtained = 0.0
    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    question_results = []
    topic_stats: dict[str, dict] = {}

    for idx, q in enumerate(questions):
        q_type = str(q.get("type", "mcq")).strip().lower()
        q_marks = float(q.get("marks", marks_per_question) or marks_per_question)
        q_topic = str(q.get("subtopic") or q.get("topic") or "General").strip()
        total_marks += q_marks

        user_ans = user_answers.get(idx)
        correct_ans = q.get("correct_answers") if q_type == "multi_select" else q.get("correct_answer")

        # Handle alternate field names cleanly
        if correct_ans is None:
            correct_ans = q.get("correct_answers") or q.get("correct_answer") or ""

        user_set = normalize_option_set(user_ans)
        correct_set = normalize_option_set(correct_ans)

        is_unanswered = len(user_set) == 0
        is_correct = (not is_unanswered) and (user_set == correct_set)

        awarded = 0.0
        if is_unanswered:
            unanswered_count += 1
            status = "unanswered"
        elif is_correct:
            correct_count += 1
            awarded = q_marks
            status = "correct"
        else:
            incorrect_count += 1
            if negative_marking_enabled and negative_mark_value > 0:
                awarded = -float(negative_mark_value)
            status = "incorrect"

        marks_obtained += awarded

        t_entry = topic_stats.setdefault(q_topic, {"topic": q_topic, "correct": 0, "total": 0})
        t_entry["total"] += 1
        if is_correct:
            t_entry["correct"] += 1

        question_results.append(
            {
                "index": idx,
                "question": q.get("question", ""),
                "type": q_type,
                "subtopic": q_topic,
                "options": q.get("options", []),
                "user_answer": user_ans,
                "correct_answer": correct_ans,
                "explanation": q.get("explanation", ""),
                "status": status,
                "marks_possible": round(q_marks, 2),
                "marks_awarded": round(awarded, 2),
            }
        )

    # Clamp negative final score display to 0.0 minimum for percentage fairness
    percentage = round((max(0.0, marks_obtained) / total_marks) * 100, 1) if total_marks > 0 else 0.0

    for entry in topic_stats.values():
        entry["accuracy"] = round((entry["correct"] / entry["total"]) * 100, 1) if entry["total"] else 0.0

    return {
        "question_count": len(questions),
        "total_marks": round(total_marks, 2),
        "marks_obtained": round(marks_obtained, 2),
        "percentage": percentage,
        "correct_count": correct_count,
        "incorrect_count": incorrect_count,
        "unanswered_count": unanswered_count,
        "negative_marking_enabled": bool(negative_marking_enabled),
        "negative_mark_value": float(negative_mark_value) if negative_marking_enabled else 0.0,
        "question_results": question_results,
        "topic_breakdown": list(topic_stats.values()),
    }


def save_quiz_attempt(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    difficulty: str,
    questions: list[dict],
    user_answers: dict[int, object],
    graded: dict,
    duration_seconds: int = 0,
) -> tuple[QuizAttempt, list[str]]:
    """Save quiz definition in `quizzes` table and graded attempt in `quiz_attempts` linked via quiz_id FK."""
    marks_per_q = float(questions[0].get("marks", 1.0)) if questions else 1.0
    quiz = crud.create_quiz_record(
        session=session,
        user_id=user_id,
        subject=subject.strip() or "General",
        topic=topic.strip() or "Quiz",
        difficulty=difficulty,
        question_count=len(questions),
        marks_per_question=marks_per_q,
        questions_json=json.dumps(questions),
    )

    attempt = QuizAttempt(
        user_id=user_id,
        quiz_id=quiz.id,
        subject=subject.strip() or "General",
        topic=topic.strip() or "Quiz",
        difficulty=difficulty,
        question_count=graded["question_count"],
        total_marks=graded["total_marks"],
        marks_obtained=graded["marks_obtained"],
        percentage=graded["percentage"],
        correct_count=graded["correct_count"],
        incorrect_count=graded["incorrect_count"],
        unanswered_count=graded["unanswered_count"],
        negative_marking_enabled=graded["negative_marking_enabled"],
        negative_mark_value=graded["negative_mark_value"],
        duration_seconds=max(0, int(duration_seconds)),
        questions_json=json.dumps(questions),
        answers_json=json.dumps({str(k): v for k, v in user_answers.items()}),
        topic_breakdown_json=json.dumps(graded["topic_breakdown"]),
    )
    crud.create_quiz_attempt_record(session, attempt)

    est_minutes = max(2, round(max(60, duration_seconds) / 60))
    perfect_bonus = config.POINTS_CONFIG["quiz_perfect_bonus"] if graded["percentage"] >= 99.99 else 0

    celebrations = record_learning_activity(
        session=session,
        user_id=user_id,
        activity_type="quiz",
        subject=attempt.subject,
        topic=attempt.topic,
        minutes=est_minutes,
        points_key="quiz_completed",
        bonus_points=perfect_bonus,
        description=f"Completed quiz: {attempt.topic} ({attempt.percentage:.0f}%)",
    )

    if graded["percentage"] >= 99.99:
        celebrations.insert(0, "💯 Excellent! You scored **100%** on this quiz! (+50 bonus points!)")
    else:
        prior_count = len(list_quiz_attempts(session, user_id))
        if prior_count == 1:
            celebrations.insert(0, "🎉 Congratulations! You completed your first quiz!")

    return attempt, celebrations


def list_quiz_attempts(session: Session, user_id: int, limit: int = 50) -> list[QuizAttempt]:
    """Fetch saved quiz attempts ordered newest first."""
    return list(
        session.scalars(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.created_at.desc())
            .limit(limit)
        ).all()
    )
