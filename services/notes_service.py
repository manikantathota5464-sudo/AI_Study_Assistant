"""
services/notes_service.py - Persistence for `notes` and `downloads` tables via crud.py.
"""

import json

from sqlalchemy.orm import Session

import crud
from models import Note
from services.gamification import record_learning_activity


def save_note(
    session: Session,
    user_id: int,
    subject: str,
    topic: str,
    title: str,
    data: dict,
    markdown_content: str,
) -> tuple[Note, list[str]]:
    """Save generated study notes to the `notes` table and award points/badges."""
    note = crud.create_note_record(
        session=session,
        user_id=user_id,
        subject=subject.strip() or "General",
        topic=topic.strip(),
        title=title.strip() or topic.strip(),
        content_json=json.dumps(data),
        markdown_content=markdown_content,
    )

    celebrations = record_learning_activity(
        session=session,
        user_id=user_id,
        activity_type="notes",
        subject=note.subject,
        topic=note.topic,
        minutes=5,
        points_key="notes_generated",
        description=f"Generated study notes: {note.title}",
    )
    return note, celebrations


def list_notes(session: Session, user_id: int, limit: int = 50) -> list[Note]:
    """Return all saved study notes for a user, newest first."""
    return crud.get_notes_for_user(session, user_id, limit=limit)


def delete_note(session: Session, user_id: int, note_id: int) -> tuple[bool, str]:
    """Delete a saved study note owned by the user."""
    if not crud.delete_note_record(session, user_id, note_id):
        return (False, "Note not found.")
    return (True, "Study note deleted.")


def record_download(session: Session, user_id: int, note_id: int, file_format: str) -> None:
    """Record a download event (pdf, docx, txt, md) in the `downloads` table."""
    crud.create_download_record(session, user_id, note_id, file_format)


def list_downloads(session: Session, user_id: int, limit: int = 30):
    """Return recent note downloads for the user."""
    return crud.get_downloads_for_user(session, user_id, limit=limit)
