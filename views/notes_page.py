"""
views/notes_page.py - Page 3: Smart Notes Generator with diagrams, charts, preview & PDF/DOCX/TXT/MD exports.
"""

import json

import streamlit as st

from database import User, get_db
from llm import LLMError
from services.export_service import (
    _generate_note_visual_pngs,
    build_note_docx,
    build_note_pdf,
    build_note_txt,
)
from services.notes_service import delete_note, list_downloads, list_notes, record_download, save_note
from tools import generate_smart_notes
from views.ui_helpers import queue_celebrations, render_empty_state


def _slugify(text: str) -> str:
    clean = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in text.strip())
    return clean[:50].strip("_") or "study_notes"


def _render_note_preview_and_exports(user: User, note_id: int | None, subject: str, topic: str, data: dict, markdown_text: str) -> None:
    st.markdown("---")
    st.subheader(f"📖 Preview: {data.get('title', topic)}")

    # Visuals generated from Gemini JSON (shared between UI preview, PDF, and DOCX)
    pngs = _generate_note_visual_pngs(data, topic)

    preview_tab, visuals_tab, exam_tab = st.tabs(["📄 Formatted Notes", "🎨 Diagrams & Chart", "🎯 Exam Qs & Quick Revision"])
    with preview_tab:
        st.markdown(markdown_text)

    with visuals_tab:
        if not pngs:
            st.info("No diagrams or chart data included in this note.")
        else:
            if pngs.get("flowchart"):
                st.markdown("#### Process Flowchart")
                st.image(pngs["flowchart"], use_container_width=True)
            if pngs.get("mind_map"):
                st.markdown("#### Concept Mind Map")
                st.image(pngs["mind_map"], use_container_width=True)
            if pngs.get("chart"):
                st.markdown("#### Educational Chart")
                st.image(pngs["chart"], use_container_width=True)

    with exam_tab:
        exam_qs = data.get("exam_questions") or []
        if exam_qs:
            for idx, q in enumerate(exam_qs, 1):
                if isinstance(q, dict):
                    with st.expander(f"Q{idx}: {q.get('question', '')}"):
                        st.write(q.get("answer_hint") or "Focus on definitions, steps, and examples.")
                else:
                    st.markdown(f"**{idx}.** {q}")
        else:
            st.info("No exam questions found for this note.")

        quick = data.get("quick_revision") or data.get("quick_recap") or ""
        if quick:
            st.success(f"**Quick Revision:** {quick}")

    # Download options: PDF, DOCX, TXT, Markdown
    st.markdown("#### Download Notes")
    base_name = _slugify(data.get("title") or topic)

    def _log_dl(fmt: str) -> None:
        if note_id:
            with get_db() as session:
                record_download(session, user.id, note_id, fmt)

    d1, d2, d3, d4 = st.columns(4)
    with d1:
        pdf_bytes = build_note_pdf(data, subject=subject, topic=topic, visual_pngs=pngs)
        st.download_button(
            "⬇️ PDF",
            data=pdf_bytes,
            file_name=f"{base_name}.pdf",
            mime="application/pdf",
            use_container_width=True,
            key=f"dl_pdf_{note_id}_{base_name}",
            on_click=_log_dl,
            args=("pdf",),
        )
    with d2:
        docx_bytes = build_note_docx(data, subject=subject, topic=topic, visual_pngs=pngs)
        st.download_button(
            "⬇️ DOCX",
            data=docx_bytes,
            file_name=f"{base_name}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
            key=f"dl_docx_{note_id}_{base_name}",
            on_click=_log_dl,
            args=("docx",),
        )
    with d3:
        txt_bytes = build_note_txt(data, subject=subject, topic=topic)
        st.download_button(
            "⬇️ TXT",
            data=txt_bytes,
            file_name=f"{base_name}.txt",
            mime="text/plain",
            use_container_width=True,
            key=f"dl_txt_{note_id}_{base_name}",
            on_click=_log_dl,
            args=("txt",),
        )
    with d4:
        st.download_button(
            "⬇️ Markdown",
            data=markdown_text.encode("utf-8"),
            file_name=f"{base_name}.md",
            mime="text/markdown",
            use_container_width=True,
            key=f"dl_md_{note_id}_{base_name}",
            on_click=_log_dl,
            args=("md",),
        )


def render_notes_page(user: User) -> None:
    st.title("📝 Smart Notes Generator")
    st.caption("Generate structured study notes with diagrams, mind maps, charts, exam questions, and PDF/DOCX/TXT/MD exports.")

    tab_gen, tab_lib, tab_dl = st.tabs(["✨ Generate New Notes", "📚 Saved Notes Library", "⬇️ Download History"])

    with tab_gen:
        with st.form("smart_notes_form"):
            c1, c2, c3 = st.columns([2, 3, 1.5])
            with c1:
                subject = st.text_input("Subject", value=user.default_subject)
            with c2:
                topic = st.text_input("Topic", placeholder="e.g., Photosynthesis, Newton's Laws, Python Decorators")
            with c3:
                detail = st.selectbox("Depth", ["Concise", "Comprehensive", "Exam Prep"], index=1)
            generate_btn = st.form_submit_button("Generate Smart Notes", type="primary")

        if generate_btn:
            if not topic.strip():
                st.warning("Please enter a topic before generating notes.")
            else:
                try:
                    with st.spinner("Generating Smart Notes, diagrams, mind map, and chart with Gemini..."):
                        result = generate_smart_notes(subject=subject, topic=topic, detail_level=detail)
                    with get_db() as session:
                        note, celebrations = save_note(
                            session=session,
                            user_id=user.id,
                            subject=subject,
                            topic=topic,
                            title=result["data"].get("title", topic),
                            data=result["data"],
                            markdown_content=result["markdown"],
                        )
                        st.session_state["active_note"] = {
                            "id": note.id,
                            "subject": note.subject,
                            "topic": note.topic,
                            "data": result["data"],
                            "markdown": result["markdown"],
                        }
                    queue_celebrations(celebrations)
                    st.rerun()
                except (ValueError, LLMError) as exc:
                    st.error(str(exc))

        active = st.session_state.get("active_note")
        if active:
            _render_note_preview_and_exports(
                user=user,
                note_id=active["id"],
                subject=active["subject"],
                topic=active["topic"],
                data=active["data"],
                markdown_text=active["markdown"],
            )

    with tab_lib:
        with get_db() as session:
            notes = list_notes(session, user.id)
        if not notes:
            render_empty_state("📚", "No saved notes yet", "Generate your first Smart Notes sheet above and it will appear here.")
        else:
            for note in notes:
                with st.expander(f"📘 {note.title} — {note.subject} ({note.created_at.strftime('%Y-%m-%d %H:%M')})"):
                    c1, c2 = st.columns([4, 1])
                    with c1:
                        if st.button("Open Preview & Downloads", key=f"open_note_{note.id}"):
                            st.session_state["active_note"] = {
                                "id": note.id,
                                "subject": note.subject,
                                "topic": note.topic,
                                "data": json.loads(note.content_json),
                                "markdown": note.markdown_content,
                            }
                            st.success("Loaded! Switch to 'Generate New Notes' tab to preview and download.")
                    with c2:
                        if st.button("Delete", key=f"del_note_{note.id}"):
                            with get_db() as session:
                                delete_note(session, user.id, note.id)
                            if st.session_state.get("active_note", {}).get("id") == note.id:
                                st.session_state.pop("active_note", None)
                            st.rerun()
                    st.markdown(note.markdown_content[:1200] + ("..." if len(note.markdown_content) > 1200 else ""))

    with tab_dl:
        with get_db() as session:
            dls = list_downloads(session, user.id)
        if not dls:
            render_empty_state("⬇️", "No downloads yet", "Download any note in PDF, DOCX, TXT, or Markdown to track it here.")
        else:
            rows = [
                {
                    "Format": d.file_format.upper(),
                    "Note ID": d.note_id,
                    "Downloaded At": d.downloaded_at.strftime("%Y-%m-%d %H:%M"),
                }
                for d in dls
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
