"""
views/analytics_page.py - Page 7: Progress and Analytics (real SQLite history).
"""

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import select

from database import QuizAttempt, StudySession, StudyTask, User, get_db
from views.ui_helpers import render_empty_state, render_metric_card


def render_analytics_page(user: User) -> None:
    st.title("📊 Progress & Analytics")
    st.caption("Deep breakdown of your real study hours, quiz accuracy trends, activity mix, and completed tasks.")

    with get_db() as session:
        sessions = list(
            session.scalars(
                select(StudySession)
                .where(StudySession.user_id == user.id)
                .order_by(StudySession.session_date.asc())
            ).all()
        )
        quizzes = list(
            session.scalars(
                select(QuizAttempt)
                .where(QuizAttempt.user_id == user.id)
                .order_by(QuizAttempt.created_at.asc())
            ).all()
        )
        tasks = list(
            session.scalars(select(StudyTask).where(StudyTask.user_id == user.id)).all()
        )

    total_min = sum(s.minutes for s in sessions)
    avg_q = sum(q.percentage for q in quizzes) / len(quizzes) if quizzes else 0.0
    best_q = max((q.percentage for q in quizzes), default=0.0)
    done_tasks = sum(1 for t in tasks if t.status == "Completed")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Time", f"{total_min / 60:.1f}h", f"{len(sessions)} sessions", "#4F46E5")
    with c2:
        render_metric_card("Average Quiz", f"{avg_q:.1f}%" if quizzes else "—", f"{len(quizzes)} attempts", "#0EA5E9")
    with c3:
        render_metric_card("Best Quiz", f"{best_q:.1f}%" if quizzes else "—", "Personal record", "#10B981")
    with c4:
        render_metric_card("Tasks Completed", f"{done_tasks}/{len(tasks)}", "From Study Planner", "#F59E0B")

    st.divider()
    l_col, r_col = st.columns(2)

    with l_col:
        st.subheader("Study Minutes by Subject")
        if sessions:
            df_s = pd.DataFrame([{"Subject": s.subject, "Minutes": s.minutes} for s in sessions])
            df_grp = df_s.groupby("Subject", as_index=False)["Minutes"].sum()
            fig = px.pie(df_grp, names="Subject", values="Minutes", hole=0.45)
            fig.update_layout(height=340)
            st.plotly_chart(fig, use_container_width=True)
        else:
            render_empty_state("⏱️", "No study sessions recorded", "Complete tasks, notes, quizzes, or log time in the Study Planner.")

    with r_col:
        st.subheader("Activity Mix")
        if sessions:
            df_a = pd.DataFrame([{"Activity": s.activity_type.title(), "Count": 1} for s in sessions])
            df_act = df_a.groupby("Activity", as_index=False)["Count"].sum()
            fig = px.bar(df_act, x="Activity", y="Count", color="Activity", text_auto=True)
            fig.update_layout(height=340, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            render_empty_state("📌", "No activity yet", "Start learning across tools to visualize your study mix.")

    st.subheader("Quiz Score Trend Over Time")
    if quizzes:
        df_q = pd.DataFrame(
            [
                {
                    "Attempt": q.created_at.strftime("%b %d %H:%M"),
                    "Percentage": q.percentage,
                    "Subject": q.subject,
                    "Topic": q.topic,
                }
                for q in quizzes
            ]
        )
        fig = px.line(df_q, x="Attempt", y="Percentage", markers=True, hover_data=["Subject", "Topic"], range_y=[0, 105])
        fig.update_layout(height=330, yaxis_title="Score (%)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        render_empty_state("📈", "No quiz trend yet", "Take at least one quiz to track your score improvement over time.")
