"""
views/quiz_page.py - Page 5: Advanced Quiz Center
Features: MCQ, Multi-Select, True/False, Difficulty, Custom count, Timer,
One question at a time, Previous/Next navigation, Marks system, optional Negative marking,
Topic-wise performance, Explanations, and persistent attempt history.
"""

import time

import pandas as pd
import plotly.express as px
import streamlit as st

from database import User, get_db
from llm import LLMError
from services.quiz_service import grade_quiz, list_quiz_attempts, save_quiz_attempt
from tools import generate_advanced_quiz
from views.ui_helpers import queue_celebrations, render_empty_state, render_metric_card


def _submit_active_quiz(user: User) -> None:
    state = st.session_state.get("active_quiz")
    if not state or state.get("submitted"):
        return

    elapsed = int(time.time() - state["start_time"])
    graded = grade_quiz(
        questions=state["questions"],
        user_answers=state["answers"],
        marks_per_question=state["marks_per_question"],
        negative_marking_enabled=state["negative_enabled"],
        negative_mark_value=state["negative_value"],
    )

    with get_db() as session:
        _, celebrations = save_quiz_attempt(
            session=session,
            user_id=user.id,
            subject=state["subject"],
            topic=state["topic"],
            difficulty=state["difficulty"],
            questions=state["questions"],
            user_answers=state["answers"],
            graded=graded,
            duration_seconds=elapsed,
        )

    state["submitted"] = True
    state["graded"] = graded
    state["elapsed"] = elapsed
    queue_celebrations(celebrations)


def _render_quiz_results(state: dict) -> None:
    g = state["graded"]
    st.subheader(f"📊 Final Result: {state['topic']}")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Marks", f"{g['total_marks']:g}", f"{g['question_count']} questions", "#4F46E5")
    with c2:
        render_metric_card("Marks Obtained", f"{g['marks_obtained']:g}", "Negative marking ON" if g["negative_marking_enabled"] else "No negative marking", "#0EA5E9")
    with c3:
        render_metric_card("Percentage", f"{g['percentage']:g}%", f"Time: {state['elapsed'] // 60}m {state['elapsed'] % 60}s", "#10B981")
    with c4:
        render_metric_card("Correct Answers", f"{g['correct_count']}/{g['question_count']}", f"Incorrect: {g['incorrect_count']} | Skipped: {g['unanswered_count']}", "#F59E0B")

    # Topic-wise performance chart
    if g["topic_breakdown"]:
        st.markdown("#### Topic-Wise Performance")
        df_t = pd.DataFrame(g["topic_breakdown"])
        fig = px.bar(df_t, x="topic", y="accuracy", color="accuracy", color_continuous_scale="Tealgrn", range_y=[0, 100], text_auto=True)
        fig.update_layout(height=300, yaxis_title="Accuracy (%)", xaxis_title="Subtopic", coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Detailed Answer Review & Explanations")
    for res in g["question_results"]:
        icon = "✅" if res["status"] == "correct" else ("⏭️" if res["status"] == "unanswered" else "❌")
        with st.expander(f"{icon} Q{res['index'] + 1}: {res['question']} ({res['marks_awarded']:+g} / {res['marks_possible']:g} marks)"):
            st.write(f"**Your answer:** {res['user_answer'] if res['user_answer'] not in (None, [], '') else 'Not answered'}")
            st.write(f"**Correct answer:** {res['correct_answer']}")
            if res["explanation"]:
                st.info(f"**Explanation:** {res['explanation']}")

    if st.button("Start Another Quiz", type="primary"):
        st.session_state.pop("active_quiz", None)
        st.rerun()


def render_quiz_page(user: User) -> None:
    st.title("❓ Quiz Center")
    st.caption("Timed interactive quizzes with MCQ, Multiple-Select, True/False, custom marks, optional negative marking, and saved attempts.")

    tab_take, tab_hist = st.tabs(["🎯 Take a Quiz", "📜 Past Attempts"])

    with tab_take:
        state = st.session_state.get("active_quiz")

        if state and state.get("submitted"):
            _render_quiz_results(state)
        elif state and not state.get("submitted"):
            questions = state["questions"]
            total_q = len(questions)
            idx = state["current_index"]
            q = questions[idx]

            # Countdown timer status
            time_limit_sec = state["time_limit_minutes"] * 60
            elapsed = int(time.time() - state["start_time"])
            remaining = max(0, time_limit_sec - elapsed)
            mins_left, secs_left = divmod(remaining, 60)

            h1, h2, h3 = st.columns([2, 1.5, 1.5])
            with h1:
                st.markdown(f"**{state['subject']} — {state['topic']}** ({state['difficulty']})")
            with h2:
                st.progress((idx + 1) / total_q, text=f"Question {idx + 1} of {total_q}")
            with h3:
                if state["time_limit_minutes"] > 0:
                    if remaining == 0:
                        st.error("⏰ Time is up! Submitting quiz...")
                        _submit_active_quiz(user)
                        st.rerun()
                    st.metric("Time Remaining", f"{mins_left:02d}:{secs_left:02d}")
                else:
                    st.metric("Timer", "Untimed")

            st.divider()
            q_type = q["type"]
            type_label = {"mcq": "Single Choice (MCQ)", "multi_select": "Multiple Select", "true_false": "True / False"}.get(q_type, "MCQ")
            st.caption(f"Type: **{type_label}**  |  Subtopic: **{q.get('subtopic', 'General')}**  |  Marks: **{q.get('marks', state['marks_per_question']):g}**")
            st.subheader(f"Q{idx + 1}. {q['question']}")

            current_saved = state["answers"].get(idx)
            if q_type == "multi_select":
                default_list = current_saved if isinstance(current_saved, list) else []
                selection = st.multiselect(
                    "Select ALL correct options:",
                    options=q["options"],
                    default=[o for o in default_list if o in q["options"]],
                    key=f"q_widget_{state['quiz_id']}_{idx}",
                )
                state["answers"][idx] = selection
            else:
                radio_index = q["options"].index(current_saved) if current_saved in q["options"] else None
                selection = st.radio(
                    "Choose one answer:",
                    options=q["options"],
                    index=radio_index,
                    key=f"q_widget_{state['quiz_id']}_{idx}",
                )
                if selection is not None:
                    state["answers"][idx] = selection

            st.divider()
            nav_l, nav_c, nav_r = st.columns([1, 2, 1])
            with nav_l:
                if st.button("⬅️ Previous", disabled=(idx == 0), use_container_width=True):
                    state["current_index"] = max(0, idx - 1)
                    st.rerun()
            with nav_c:
                answered_count = sum(1 for v in state["answers"].values() if v not in (None, [], ""))
                st.caption(f"Answered {answered_count} of {total_q} questions")
                if st.button("Submit Quiz", type="primary", use_container_width=True):
                    _submit_active_quiz(user)
                    st.rerun()
            with nav_r:
                if st.button("Next ➡️", disabled=(idx >= total_q - 1), use_container_width=True):
                    state["current_index"] = min(total_q - 1, idx + 1)
                    st.rerun()
        else:
            with st.form("quiz_builder_form"):
                c1, c2 = st.columns(2)
                with c1:
                    subject = st.text_input("Subject", value=user.default_subject)
                    topic = st.text_input("Topic", placeholder="e.g., Python Functions, Cellular Respiration, Quadratic Equations")
                    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
                with c2:
                    num_q = st.slider("Number of Questions", min_value=2, max_value=20, value=5)
                    q_types = st.multiselect(
                        "Question Types",
                        options=["mcq", "multi_select", "true_false"],
                        default=["mcq", "multi_select", "true_false"],
                        format_func=lambda k: {"mcq": "MCQ", "multi_select": "Multiple Select", "true_false": "True / False"}[k],
                    )
                    marks_per_q = st.number_input("Marks per Question", min_value=1.0, max_value=20.0, value=5.0, step=1.0)

                t1, t2, t3 = st.columns(3)
                with t1:
                    timer_mins = st.number_input("Timer (minutes, 0 = untimed)", min_value=0, max_value=120, value=10, step=1)
                with t2:
                    neg_enabled = st.checkbox("Enable Negative Marking", value=False)
                with t3:
                    neg_value = st.number_input("Penalty per wrong answer", min_value=0.0, max_value=10.0, value=1.0, step=0.25)

                start_btn = st.form_submit_button("Generate & Start Quiz", type="primary")

            if start_btn:
                if not topic.strip():
                    st.warning("Please enter a quiz topic.")
                elif not q_types:
                    st.warning("Please select at least one question type.")
                else:
                    try:
                        with st.spinner("Generating custom quiz questions with Gemini..."):
                            qs = generate_advanced_quiz(
                                subject=subject,
                                topic=topic,
                                difficulty=difficulty,
                                num_questions=num_q,
                                question_types=q_types,
                                marks_per_question=marks_per_q,
                            )
                        st.session_state["active_quiz"] = {
                            "quiz_id": int(time.time() * 1000),
                            "subject": subject.strip() or "General",
                            "topic": topic.strip(),
                            "difficulty": difficulty,
                            "questions": qs,
                            "answers": {},
                            "current_index": 0,
                            "marks_per_question": float(marks_per_q),
                            "negative_enabled": bool(neg_enabled),
                            "negative_value": float(neg_value) if neg_enabled else 0.0,
                            "time_limit_minutes": int(timer_mins),
                            "start_time": time.time(),
                            "submitted": False,
                        }
                        st.rerun()
                    except (ValueError, LLMError) as exc:
                        st.error(str(exc))

    with tab_hist:
        with get_db() as session:
            attempts = list_quiz_attempts(session, user.id)
        if not attempts:
            render_empty_state("📜", "No quiz attempts yet", "Take a quiz in the first tab to build your real score history.")
        else:
            rows = [
                {
                    "Date": a.created_at.strftime("%Y-%m-%d %H:%M"),
                    "Subject": a.subject,
                    "Topic": a.topic,
                    "Difficulty": a.difficulty,
                    "Score": f"{a.marks_obtained:g}/{a.total_marks:g}",
                    "Percentage": f"{a.percentage:.1f}%",
                    "Correct": f"{a.correct_count}/{a.question_count}",
                    "Neg. Marking": "Yes" if a.negative_marking_enabled else "No",
                }
                for a in attempts
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
