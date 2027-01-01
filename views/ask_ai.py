"""
views/ask_ai.py - Page 2: Ask AI Chat (preserves original 5-step AI Agent + DB chat history!).
"""

import json

import streamlit as st
from sqlalchemy import delete, select

import config
from agent import run_agent
from database import ChatMessage, User, get_db
from llm import LLMError
from services.gamification import record_learning_activity
from services.notes_service import save_note
from views.ui_helpers import queue_celebrations


def _load_chat_history(user_id: int) -> list[dict]:
    with get_db() as session:
        rows = session.scalars(
            select(ChatMessage)
            .where(ChatMessage.user_id == user_id)
            .order_by(ChatMessage.id.asc())
        ).all()
        messages = []
        for r in rows:
            data = None
            if r.data_json:
                try:
                    data = json.loads(r.data_json)
                except json.JSONDecodeError:
                    data = None
            messages.append(
                {
                    "role": r.role,
                    "content": r.content,
                    "tool_key": r.tool_key,
                    "tool_name": r.tool_name,
                    "reason": r.reason,
                    "data": data,
                }
            )
        return messages


def _render_assistant_details(message: dict) -> None:
    tool_name = message.get("tool_name")
    reason = message.get("reason")
    data = message.get("data")
    tool_key = message.get("tool_key")

    if tool_name:
        caption_text = f"**Tool used:** {tool_name}"
        if reason:
            caption_text += f"  \n**Why:** {reason}"
        st.caption(caption_text)

    if tool_key == "quiz" and isinstance(data, dict) and data.get("questions"):
        with st.expander("Show Answers & Explanations"):
            for index, item in enumerate(data["questions"], start=1):
                if not isinstance(item, dict):
                    continue
                st.markdown(f"**Q{index} Answer:** {item.get('correct_answer', 'N/A')}")
                if item.get("explanation"):
                    st.write(item["explanation"])

    if isinstance(data, dict) and data:
        with st.expander("View JSON Output"):
            st.json(data)


def _render_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            _render_assistant_details(message)


def render_ask_ai(user: User) -> None:
    st.title("💬 Ask AI")
    st.caption("Ask questions, generate notes, quizzes, study plans, or summaries — Auto mode picks the best tool!")

    top_l, top_r = st.columns([3, 1])
    with top_l:
        tool_keys = list(config.TOOL_MENU_OPTIONS.keys())
        selected_tool = st.selectbox(
            "Tool mode",
            options=tool_keys,
            format_func=lambda k: config.TOOL_MENU_OPTIONS[k],
            index=0,
            help="Leave on 'Auto' to let Gemini choose the right study tool.",
        )
    with top_r:
        st.write("")
        if st.button("Clear Chat History", use_container_width=True):
            with get_db() as session:
                session.execute(delete(ChatMessage).where(ChatMessage.user_id == user.id))
            st.rerun()

    messages = _load_chat_history(user.id)

    chat_container = st.container()
    with chat_container:
        if not messages:
            st.info(
                "Ask a question, request notes, generate a quiz, build a study timetable, "
                "or paste text to summarize. Everything is saved in your personal history!"
            )
        for msg in messages:
            _render_message(msg)

    st.divider()

    with st.form(key="ask_ai_form", clear_on_submit=True):
        user_input = st.text_area(
            f"Type your request ({config.TOOL_MENU_OPTIONS[selected_tool]}):",
            height=100,
            placeholder="Example: Explain recursion in simple English with an analogy...",
        )
        send_clicked = st.form_submit_button("Send", type="primary")

    if send_clicked:
        cleaned_input = user_input.strip()
        if not cleaned_input:
            st.warning("Please type a question or study request before clicking Send.")
            return

        prior_history = list(messages)
        user_msg = {"role": "user", "content": cleaned_input}

        with chat_container:
            _render_message(user_msg)
            try:
                with st.spinner("Gemini is thinking and selecting the best tool..."):
                    result = run_agent(
                        user_input=cleaned_input,
                        selected_tool=selected_tool,
                        history=prior_history,
                    )

                with get_db() as session:
                    session.add(ChatMessage(user_id=user.id, role="user", content=cleaned_input))
                    session.add(
                        ChatMessage(
                            user_id=user.id,
                            role="assistant",
                            content=result["output"],
                            tool_key=result["tool_key"],
                            tool_name=result["tool_name"],
                            reason=result["reason"],
                            data_json=json.dumps(result["data"]) if result.get("data") else None,
                        )
                    )
                    celebrations = []
                    if result["tool_key"] == "notes":
                        _, celebrations = save_note(
                            session=session,
                            user_id=user.id,
                            subject=user.default_subject,
                            topic=cleaned_input[:120],
                            title=result["data"].get("title", cleaned_input[:120]),
                            data=result["data"],
                            markdown_content=result["output"],
                        )
                    elif result["tool_key"] == "summarizer":
                        celebrations = record_learning_activity(
                            session, user.id, "summary", user.default_subject, 3, "summary_generated",
                            description="Summarized study material in Ask AI", topic=cleaned_input[:100],
                        )
                    else:
                        celebrations = record_learning_activity(
                            session, user.id, "qa", user.default_subject, 2, "question_asked",
                            description=f"Used {result['tool_name']}", topic=cleaned_input[:100],
                        )

                assistant_msg = {
                    "role": "assistant",
                    "content": result["output"],
                    "tool_key": result["tool_key"],
                    "tool_name": result["tool_name"],
                    "reason": result["reason"],
                    "data": result["data"],
                }
                _render_message(assistant_msg)
                if celebrations:
                    queue_celebrations(celebrations)
                    st.rerun()

            except (ValueError, LLMError) as exc:
                st.error(str(exc))
