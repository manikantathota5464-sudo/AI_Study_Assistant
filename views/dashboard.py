"""
views/dashboard.py - Page 1: Student Dashboard (100% real SQLite records).
"""

from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import func, select

import crud
from database import QuizAttempt, StudySession, User, get_db
from services.auth_service import get_user_local_date
from services.gamification import get_rewards_summary
from views.ui_helpers import render_empty_state, render_metric_card


def render_dashboard(user: User) -> None:
    st.title(f"Welcome back, {user.full_name} 👋")
    st.caption("Your real-time learning summary powered directly by your SQLite database.")

    with get_db() as session:
        today = get_user_local_date(user.timezone)
        rewards = get_rewards_summary(session, user.id)
        stats = crud.get_dashboard_stats(session, user.id)

        total_minutes = stats["total_minutes"]
        total_hours = stats["total_hours"]
        quizzes_completed = stats["quizzes_completed"]
        avg_score_text = f"{stats['average_score']:.1f}%" if stats["average_score"] is not None else "—"
        notes_generated = stats["notes_generated"]

        # Last 7 calendar days study activity
        since_7 = today - timedelta(days=6)
        recent_sessions = crud.get_study_sessions_for_user(session, user.id, since_date=since_7)
        quiz_rows = crud.get_quiz_attempts_for_user(session, user.id, limit=200)

    # Top KPI row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Study Hours", f"{total_hours}h", f"{total_minutes} minutes logged", "#4F46E5")
    with c2:
        render_metric_card("Quizzes Completed", str(quizzes_completed), f"Avg score: {avg_score_text}", "#0EA5E9")
    with c3:
        render_metric_card("Notes Generated", str(notes_generated), "Saved in your library", "#10B981")
    with c4:
        render_metric_card(
            "Reward Points",
            str(rewards["total_points"]),
            f"{rewards['unlocked_count']}/{rewards['total_badges']} badges unlocked",
            "#F59E0B",
        )

    # Second KPI row: Streaks + Daily Goal
    s1, s2, s3 = st.columns([1, 1, 2])
    streaks = rewards["streaks"]
    with s1:
        render_metric_card(
            "Current Streak",
            f"{streaks['current_streak']}d",
            "Studied today ✅" if streaks["studied_today"] else "Log study today!",
            "#EC4899",
        )
    with s2:
        render_metric_card(
            "Longest Streak",
            f"{streaks['longest_streak']}d",
            f"{streaks['weekly_active_days']}/7 active days this week",
            "#8B5CF6",
        )
    with s3:
        st.markdown(f"**Today's Study Goal:** {rewards['minutes_today']} / {rewards['goal_minutes']} minutes ({rewards['goal_percent']}%)")
        st.progress(rewards["goal_percent"] / 100.0)
        if rewards["goal_percent"] >= 100:
            st.success("Daily goal achieved! Great consistency!")
        else:
            remaining = max(0, rewards["goal_minutes"] - rewards["minutes_today"])
            st.caption(f"{remaining} more minutes to reach today's goal and earn +40 bonus points.")

    st.divider()

    # Interactive Charts Row
    chart_l, chart_r = st.columns(2)
    with chart_l:
        st.subheader("Weekly Learning Activity")
        day_buckets = {(today - timedelta(days=i)): 0 for i in range(6, -1, -1)}
        for sess in recent_sessions:
            if sess.session_date in day_buckets:
                day_buckets[sess.session_date] += sess.minutes
        if any(v > 0 for v in day_buckets.values()):
            df_week = pd.DataFrame(
                {"Date": [d.strftime("%b %d") for d in day_buckets.keys()], "Minutes": list(day_buckets.values())}
            )
            fig = px.bar(df_week, x="Date", y="Minutes", color="Minutes", color_continuous_scale="Purples", text_auto=True)
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=20, b=10), showlegend=False, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            render_empty_state("📈", "No weekly activity yet", "Complete a study task, quiz, or notes sheet to see your real chart.")

    with chart_r:
        st.subheader("Subject-Wise Quiz Performance")
        if quiz_rows:
            df_q = pd.DataFrame([{"Subject": q.subject, "Score": q.percentage} for q in quiz_rows])
            df_subj = df_q.groupby("Subject", as_index=False)["Score"].mean().round(1)
            fig = px.bar(df_subj, x="Subject", y="Score", color="Subject", range_y=[0, 100], text_auto=True)
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=20, b=10), showlegend=False, yaxis_title="Avg Score (%)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            render_empty_state("🎯", "No quizzes taken yet", "Open Quiz Center to take your first graded quiz.")

    st.divider()

    # Recent Achievements (strictly unlocked badges only!)
    st.subheader("Recent Achievements")
    unlocked = [b for b in rewards["badges"] if b["unlocked"]]
    if unlocked:
        cols = st.columns(min(4, len(unlocked)))
        for idx, badge in enumerate(unlocked[:4]):
            with cols[idx]:
                st.markdown(
                    f"""
                    <div class="badge-card badge-unlocked">
                        <div style="font-size:2rem;">{badge['icon']}</div>
                        <div style="font-weight:700;margin-top:4px;">{badge['title']}</div>
                        <div style="font-size:0.78rem;opacity:0.8;">Gift: {badge['gift_icon']} {badge['gift']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        render_empty_state(
            "🏆",
            "No badges unlocked yet",
            "Earn real badges by generating your first notes, taking a quiz, or keeping a daily streak!",
        )
