"""
views/planner_page.py - Page 6: Interactive 3D Study Planner
Features: Daily/Weekly/Calendar views, full CRUD (add/edit/delete/complete),
upcoming deadlines, exam countdown, daily goals, study time tracking,
AI schedule generator, and interactive 3D Plotly progress visualization.
"""

from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import User, get_db
from llm import LLMError
from services.auth_service import get_user_local_date
from services.planner_service import (
    add_exam,
    complete_task,
    create_task,
    delete_exam,
    delete_task,
    get_planner_summary,
    list_tasks,
    log_manual_study_session,
    update_task,
)
from tools import create_study_plan
from views.ui_helpers import queue_celebrations, render_empty_state, render_metric_card


def _render_3d_progress_chart(summary: dict) -> None:
    """Interactive Plotly 3D progress visualization across subjects, tasks, and completion %."""
    rows = summary["subject_rows"]
    if not rows:
        render_empty_state(
            "🧊",
            "No planner data for 3D chart yet",
            "Add a few subject-wise tasks and update their progress to explore your interactive 3D study universe!",
        )
        return

    subjects = [r["subject"] for r in rows]
    x_idx = list(range(len(subjects)))
    y_planned = [round(r["planned_min"] / 60.0, 2) for r in rows]
    z_progress = [r["avg_progress"] for r in rows]
    sizes = [max(14, min(42, r["total_tasks"] * 10 + 10)) for r in rows]
    labels = [
        f"{r['subject']}<br>Tasks: {r['completed_tasks']}/{r['total_tasks']}<br>"
        f"Planned: {r['planned_min']}m | Actual: {r['actual_min']}m<br>Progress: {r['avg_progress']}%"
        for r in rows
    ]

    fig = go.Figure(
        data=[
            go.Scatter3d(
                x=x_idx,
                y=y_planned,
                z=z_progress,
                mode="markers+text",
                text=subjects,
                textposition="top center",
                hovertext=labels,
                hoverinfo="text",
                marker=dict(
                    size=sizes,
                    color=z_progress,
                    colorscale="Viridis",
                    cmin=0,
                    cmax=100,
                    opacity=0.92,
                    colorbar=dict(title="Progress %"),
                ),
            )
        ]
    )
    # Add vertical pillar stems down to Z=0 for a crisp 3D bar-column look
    for xi, yp, zp in zip(x_idx, y_planned, z_progress):
        fig.add_trace(
            go.Scatter3d(
                x=[xi, xi],
                y=[yp, yp],
                z=[0, zp],
                mode="lines",
                line=dict(color="#6366F1", width=6),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.update_layout(
        height=460,
        margin=dict(l=0, r=0, t=25, b=0),
        scene=dict(
            xaxis=dict(title="Subject", tickvals=x_idx, ticktext=subjects),
            yaxis=dict(title="Planned Hours"),
            zaxis=dict(title="Completion %", range=[0, 105]),
        ),
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_task_card(user: User, task) -> None:
    status_badge = {"Completed": "✅", "In Progress": "🔄", "Pending": "⏳"}.get(task.status, "⏳")
    header = f"{status_badge} **{task.title}** — {task.subject} | {task.scheduled_date} ({task.time_slot}) | {task.progress_percent}%"
    with st.expander(header):
        c1, c2, c3 = st.columns(3)
        with c1:
            new_title = st.text_input("Title", value=task.title, key=f"t_title_{task.id}")
            new_subject = st.text_input("Subject", value=task.subject, key=f"t_subj_{task.id}")
            new_topic = st.text_input("Topic", value=task.topic, key=f"t_topic_{task.id}")
        with c2:
            new_date = st.date_input("Scheduled Date", value=task.scheduled_date, key=f"t_date_{task.id}")
            new_slot = st.text_input("Time Slot", value=task.time_slot, key=f"t_slot_{task.id}")
            new_status = st.selectbox(
                "Status",
                ["Pending", "In Progress", "Completed"],
                index=["Pending", "In Progress", "Completed"].index(task.status),
                key=f"t_status_{task.id}",
            )
        with c3:
            new_planned = st.number_input("Planned min", min_value=5, max_value=600, value=task.planned_minutes, key=f"t_plan_{task.id}")
            new_actual = st.number_input("Actual min", min_value=0, max_value=1440, value=task.actual_minutes, key=f"t_act_{task.id}")
            new_prog = st.slider("Progress %", 0, 100, task.progress_percent, key=f"t_prog_{task.id}")

        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("Save Changes", key=f"t_save_{task.id}", use_container_width=True):
                with get_db() as session:
                    ok, msg, celebrations = update_task(
                        session, user.id, task.id,
                        title=new_title, subject=new_subject, topic=new_topic,
                        scheduled_date=new_date, time_slot=new_slot,
                        planned_minutes=new_planned, actual_minutes=new_actual,
                        status=new_status, progress_percent=new_prog,
                    )
                if ok:
                    queue_celebrations(celebrations)
                    st.rerun()
                else:
                    st.error(msg)
        with b2:
            if task.status != "Completed":
                if st.button("Mark Completed ✅", key=f"t_done_{task.id}", type="primary", use_container_width=True):
                    with get_db() as session:
                        ok, _, celebrations = complete_task(session, user.id, task.id)
                    if ok:
                        queue_celebrations(celebrations)
                        st.rerun()
        with b3:
            if st.button("Delete 🗑️", key=f"t_del_{task.id}", use_container_width=True):
                with get_db() as session:
                    delete_task(session, user.id, task.id)
                st.rerun()


def render_planner_page(user: User) -> None:
    st.title("📅 Interactive 3D Study Planner")
    st.caption("Organize daily & weekly tasks, track exams and deadlines, log study hours, and inspect your progress in 3D.")

    today = get_user_local_date(user.timezone)
    with get_db() as session:
        summary = get_planner_summary(session, user.id, today=today)
        all_tasks = list_tasks(session, user.id)

    # Top KPI summary
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card("Total Tasks", str(summary["total_tasks"]), f"{summary['in_progress_tasks']} in progress", "#4F46E5")
    with k2:
        render_metric_card("Completed", str(summary["completed_tasks"]), f"{summary['completion_percent']}% complete", "#10B981")
    with k3:
        render_metric_card("Upcoming Deadlines", str(len(summary["upcoming_deadlines"])), "Next 14 days", "#F59E0B")
    with k4:
        next_exam = min((e["days_left"] for e in summary["exams"] if e["days_left"] >= 0), default=None)
        render_metric_card(
            "Exam Countdown",
            f"{next_exam}d" if next_exam is not None else "—",
            "Days until next exam" if next_exam is not None else "Add an exam below",
            "#EC4899",
        )

    tab_daily, tab_weekly, tab_3d, tab_exams, tab_ai = st.tabs(
        ["📋 Daily & Tasks", "📆 Weekly & Calendar", "🧊 3D Progress View", "🎯 Exams & Log Time", "✨ AI Timetable Generator"]
    )

    with tab_daily:
        with st.expander("➕ Add New Study Task", expanded=(len(all_tasks) == 0)):
            with st.form("add_task_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                with c1:
                    t_title = st.text_input("Task Title", placeholder="e.g., Revise Chapter 4 notes")
                    t_subject = st.text_input("Subject", value=user.default_subject)
                with c2:
                    t_topic = st.text_input("Topic", placeholder="e.g., Binary Trees")
                    t_date = st.date_input("Scheduled Date", value=today)
                with c3:
                    t_slot = st.text_input("Time Slot", value="05:00 PM - 06:00 PM")
                    t_mins = st.number_input("Planned Minutes", min_value=5, max_value=600, value=60, step=5)
                c4, c5 = st.columns(2)
                with c4:
                    t_priority = st.selectbox("Priority", ["High", "Medium", "Low"], index=1)
                with c5:
                    t_deadline = st.date_input("Deadline (optional)", value=None)
                t_notes = st.text_input("Notes (optional)")
                add_btn = st.form_submit_button("Add Task", type="primary")

            if add_btn:
                with get_db() as session:
                    ok, msg, _ = create_task(
                        session, user.id, title=t_title, subject=t_subject, topic=t_topic,
                        scheduled_date=t_date, time_slot=t_slot, planned_minutes=t_mins,
                        priority=t_priority, deadline_date=t_deadline, notes=t_notes,
                    )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        st.subheader("Your Tasks")
        subjects = sorted({t.subject for t in all_tasks})
        f1, f2 = st.columns(2)
        with f1:
            sel_subj = st.selectbox("Filter by Subject", ["All"] + subjects)
        with f2:
            sel_status = st.selectbox("Filter by Status", ["All", "Pending", "In Progress", "Completed"])

        filtered = [
            t for t in all_tasks
            if (sel_subj == "All" or t.subject == sel_subj) and (sel_status == "All" or t.status == sel_status)
        ]
        if not filtered:
            render_empty_state("📝", "No tasks match", "Add your first task above to start tracking progress and earning points.")
        else:
            for task in filtered:
                _render_task_card(user, task)

    with tab_weekly:
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        st.subheader(f"Weekly Schedule ({week_start.strftime('%b %d')} – {week_end.strftime('%b %d')})")
        week_cols = st.columns(7)
        for i in range(7):
            day = week_start + timedelta(days=i)
            day_tasks = [t for t in all_tasks if t.scheduled_date == day]
            with week_cols[i]:
                label = day.strftime("%a\n%d %b")
                if day == today:
                    st.markdown(f"**📍 {label}**")
                else:
                    st.markdown(f"**{label}**")
                if not day_tasks:
                    st.caption("Free")
                else:
                    for dt in day_tasks:
                        icon = "✅" if dt.status == "Completed" else "🔹"
                        st.caption(f"{icon} {dt.title} ({dt.planned_minutes}m)")

        st.divider()
        st.subheader("Calendar Table")
        if all_tasks:
            df_cal = pd.DataFrame(
                [
                    {
                        "Date": t.scheduled_date,
                        "Time": t.time_slot,
                        "Subject": t.subject,
                        "Task": t.title,
                        "Status": t.status,
                        "Progress %": t.progress_percent,
                        "Deadline": t.deadline_date or "",
                    }
                    for t in all_tasks
                ]
            )
            st.dataframe(df_cal, use_container_width=True, hide_index=True)
        else:
            st.info("No scheduled tasks yet.")

    with tab_3d:
        st.subheader("Interactive 3D Subject Progress Visualization")
        st.caption("Drag to orbit! X = Subject, Y = Planned Hours, Z = Completion %, Bubble Size = Number of Tasks.")
        _render_3d_progress_chart(summary)

    with tab_exams:
        cl, cr = st.columns(2)
        with cl:
            st.subheader("Exam Countdown")
            with st.form("add_exam_form", clear_on_submit=True):
                e_title = st.text_input("Exam Name", placeholder="e.g., Midterm Exam")
                e_subj = st.text_input("Subject", value=user.default_subject, key="exam_subj")
                e_date = st.date_input("Exam Date", value=today + timedelta(days=14))
                e_target = st.number_input("Target Score %", 1, 100, 90)
                if st.form_submit_button("Add Exam", type="primary"):
                    with get_db() as session:
                        ok, msg, _ = add_exam(session, user.id, e_title, e_subj, e_date, e_target)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

            for ex in summary["exams"]:
                days_text = f"{ex['days_left']} days left" if ex["days_left"] >= 0 else f"{abs(ex['days_left'])} days ago"
                ec1, ec2 = st.columns([4, 1])
                with ec1:
                    st.info(f"**{ex['title']}** ({ex['subject']}) — {ex['exam_date']} • **{days_text}** • Target: {ex['target_score']}%")
                with ec2:
                    if st.button("Remove", key=f"del_exam_{ex['id']}"):
                        with get_db() as session:
                            delete_exam(session, user.id, ex["id"])
                        st.rerun()

        with cr:
            st.subheader("Log Study Time")
            st.caption("Log real focus time to build your daily goal progress and streak.")
            with st.form("log_session_form", clear_on_submit=True):
                s_subj = st.text_input("Subject Studied", value=user.default_subject, key="log_subj")
                s_topic = st.text_input("Topic (optional)")
                s_mins = st.number_input("Minutes Studied", min_value=5, max_value=720, value=30, step=5)
                if st.form_submit_button("Log Session", type="primary"):
                    with get_db() as session:
                        ok, msg, celebrations = log_manual_study_session(session, user.id, s_subj, s_topic, s_mins)
                    if ok:
                        queue_celebrations(celebrations)
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_ai:
        st.subheader("Generate AI Study Timetable & Import Tasks")
        with st.form("ai_timetable_form"):
            req = st.text_input("Describe your study goal:", placeholder="e.g., 3-hour study timetable for math and Python today")
            gen_plan = st.form_submit_button("Generate Timetable", type="primary")
        if gen_plan and req.strip():
            try:
                with st.spinner("Creating your personalized timetable with Gemini..."):
                    plan = create_study_plan(req)
                st.session_state["generated_plan"] = plan
            except (ValueError, LLMError) as exc:
                st.error(str(exc))

        gplan = st.session_state.get("generated_plan")
        if gplan:
            st.markdown(gplan["formatted_output"])
            if st.button("Import Schedule into My Planner Tasks", type="primary"):
                added = 0
                with get_db() as session:
                    for slot in gplan["data"].get("schedule", []):
                        if not isinstance(slot, dict):
                            continue
                        subj = str(slot.get("subject", "General"))
                        if "break" in subj.lower():
                            continue
                        create_task(
                            session, user.id,
                            title=str(slot.get("task", "Study block")),
                            subject=subj,
                            scheduled_date=today,
                            time_slot=str(slot.get("time_slot", "Flexible")),
                            planned_minutes=int(slot.get("minutes", 45) or 45),
                        )
                        added += 1
                st.success(f"Imported {added} study tasks into your database planner!")
                st.session_state.pop("generated_plan", None)
                st.rerun()
