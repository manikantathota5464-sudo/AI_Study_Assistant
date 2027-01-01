"""
views/rewards_page.py - Page 8: Rewards, Points Ledger, Streak Calendar, Badges & Virtual Gifts.
Every badge and point total is strictly computed from real database records.
"""

from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from database import User, get_db
from services.gamification import get_rewards_summary
from views.ui_helpers import render_empty_state, render_metric_card


def render_rewards_page(user: User) -> None:
    st.title("🏆 Rewards & Achievements")
    st.caption("Every point, streak day, badge, and virtual gift below is unlocked strictly from your real study progress.")

    with get_db() as session:
        rewards = get_rewards_summary(session, user.id)

    streaks = rewards["streaks"]
    today = rewards["today"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Points", str(rewards["total_points"]), "Real points earned", "#F59E0B")
    with c2:
        render_metric_card("Current Streak", f"{streaks['current_streak']}d", "Local calendar date", "#EC4899")
    with c3:
        render_metric_card("Longest Streak", f"{streaks['longest_streak']}d", f"{streaks['total_active_days']} total active days", "#8B5CF6")
    with c4:
        render_metric_card("Badges Unlocked", f"{rewards['unlocked_count']}/{rewards['total_badges']}", "Virtual gifts earned", "#10B981")

    st.divider()

    # Streak Calendar (last 28 days)
    st.subheader("Streak Calendar (Last 28 Days)")
    active_set = set(streaks["active_dates"])
    cal_rows = []
    for i in range(27, -1, -1):
        d = today - timedelta(days=i)
        week_idx = (27 - i) // 7
        cal_rows.append(
            {
                "Week": f"Week {week_idx + 1}",
                "Day": d.strftime("%a"),
                "Date": d.strftime("%b %d"),
                "Active": 1 if d in active_set else 0,
            }
        )
    df_cal = pd.DataFrame(cal_rows)
    pivot = df_cal.pivot_table(index="Week", columns="Day", values="Active", aggfunc="max", fill_value=0)
    day_order = [d for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] if d in pivot.columns]
    pivot = pivot[day_order]

    fig = px.imshow(
        pivot,
        color_continuous_scale=["#E2E8F0", "#10B981"],
        zmin=0,
        zmax=1,
        aspect="auto",
    )
    fig.update_layout(height=210, margin=dict(l=10, r=10, t=10, b=10), coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Green = Active learning day (counts once per local calendar date)  |  Grey = Rest day")

    st.divider()

    # Badges & Virtual Gifts Grid
    st.subheader("Badges & Virtual Gifts")
    badges = rewards["badges"]
    cols = st.columns(3)
    for idx, badge in enumerate(badges):
        with cols[idx % 3]:
            cls = "badge-unlocked" if badge["unlocked"] else "badge-locked"
            status_text = (
                f"✅ Unlocked {badge['unlocked_at'].strftime('%b %d, %Y')}"
                if badge["unlocked"] and badge["unlocked_at"]
                else "🔒 Locked"
            )
            st.markdown(
                f"""
                <div class="badge-card {cls}" style="margin-bottom:14px;">
                    <div style="font-size:2.3rem;">{badge['icon']}</div>
                    <div style="font-weight:700;font-size:1rem;margin-top:6px;">{badge['title']}</div>
                    <div style="font-size:0.82rem;opacity:0.8;margin:6px 0;">{badge['description']}</div>
                    <div style="font-size:0.85rem;font-weight:600;">Gift: {badge['gift_icon']} {badge['gift']}</div>
                    <div style="font-size:0.75rem;margin-top:6px;opacity:0.85;">{status_text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    # Recent Point Transactions Ledger
    st.subheader("Recent Points History")
    events = rewards["recent_events"]
    if not events:
        render_empty_state("✨", "No points earned yet", "Complete a study task, generate notes, or take a quiz to earn points.")
    else:
        rows = [
            {
                "Date": e.event_date,
                "Activity": e.description,
                "Points": f"+{e.points}",
            }
            for e in events
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)
