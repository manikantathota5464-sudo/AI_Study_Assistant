"""
app.py - AI Study Assistant: Interactive AI-Powered Learning Platform.

Connects all 9 pages to the real Google Gemini API (`google-genai`) and
persistent SQLite database (`SQLAlchemy`). Zero hardcoded stats or fake responses.
"""

import streamlit as st

import config
from database import get_db, init_db
from llm import test_connection
from services.auth_service import authenticate_user, create_user, get_user_by_id
from views.analytics_page import render_analytics_page
from views.ask_ai import render_ask_ai
from views.dashboard import render_dashboard
from views.notes_page import render_notes_page
from views.planner_page import render_planner_page
from views.quiz_page import render_quiz_page
from views.rewards_page import render_rewards_page
from views.settings_page import render_settings_page
from views.ui_helpers import display_pending_celebrations, inject_custom_css
from views.visual_studio import render_visual_studio

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

@st.cache_resource
def _initialize_database_once() -> None:
    """Run database table initialization and badge seeding once per Streamlit server process."""
    init_db()


# Ensure database tables exist once per Streamlit server process
_initialize_database_once()
inject_custom_css()


def _render_auth_screen() -> None:
    """Clean Login / Register screen backed by real bcrypt + SQLite user accounts."""
    st.markdown(
        f"""
        <div style="max-width:560px;margin:1rem auto;text-align:center;">
            <div style="font-size:3rem;">🎓</div>
            <h1 style="margin:0.2rem 0;">{config.APP_TITLE}</h1>
            <p style="opacity:0.78;margin-bottom:1.5rem;">{config.APP_SUBTITLE}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 2, 1])
    with center:
        tab_login, tab_reg = st.tabs(["🔐 Sign In", "✨ Create Account"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                login_btn = st.form_submit_button("Sign In", type="primary", use_container_width=True)
            if login_btn:
                with get_db() as session:
                    ok, msg, user = authenticate_user(session, username, password)
                if ok and user:
                    st.session_state["user_id"] = user.id
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        with tab_reg:
            with st.form("register_form"):
                r_name = st.text_input("Full Name", placeholder="e.g., Aarav Sharma")
                r_user = st.text_input("Username", placeholder="e.g., aarav")
                r_email = st.text_input("Email (optional)", placeholder="aarav@example.com")
                r_subject = st.text_input("Primary Subject", value="Computer Science")
                r_goal = st.number_input("Daily Study Goal (minutes)", 15, 600, 60, step=15)
                r_pass = st.text_input("Password", type="password")
                reg_btn = st.form_submit_button("Create My Account", type="primary", use_container_width=True)
            if reg_btn:
                with get_db() as session:
                    ok, msg, user = create_user(
                        session=session,
                        username=r_user,
                        full_name=r_name,
                        password=r_pass,
                        email=r_email,
                        daily_goal_minutes=int(r_goal),
                        default_subject=r_subject,
                    )
                if ok and user:
                    st.session_state["user_id"] = user.id
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        st.divider()
        is_ready, status_msg = config.validate_config()
        if is_ready:
            st.caption(f"✅ {status_msg}")
        else:
            st.warning(status_msg)


def _render_sidebar(user) -> str:
    """Professional sidebar navigation + profile + Gemini status."""
    with st.sidebar:
        st.markdown(f"### 🎓 {config.APP_TITLE}")
        st.caption(f"Signed in as **{user.full_name}** (`@{user.username}`)")
        st.divider()

        page_keys = [p[0] for p in config.APP_PAGES]
        page_labels = dict(config.APP_PAGES)

        selected_page = st.radio(
            "Navigation",
            options=page_keys,
            format_func=lambda k: page_labels[k],
            label_visibility="collapsed",
            key="sidebar_nav",
        )

        st.divider()
        is_ready, status_msg = config.validate_config()
        if is_ready:
            st.success(status_msg)
        else:
            st.warning(status_msg)

        if st.button("Test Gemini Connection", use_container_width=True):
            with st.spinner("Testing Gemini connection..."):
                ok, test_message = test_connection()
            if ok:
                st.success(test_message)
            else:
                st.error(test_message)

        if st.button("Sign Out", use_container_width=True):
            for key in ("user_id", "active_quiz", "active_note", "active_visual", "generated_plan", "pending_celebrations"):
                st.session_state.pop(key, None)
            st.rerun()

    return selected_page


def main() -> None:
    user_id = st.session_state.get("user_id")
    if not user_id:
        _render_auth_screen()
        return

    with get_db() as session:
        user = get_user_by_id(session, user_id)

    if not user:
        st.session_state.pop("user_id", None)
        _render_auth_screen()
        return

    selected_page = _render_sidebar(user)
    display_pending_celebrations(animations_enabled=user.animations_enabled)

    page_handlers = {
        "dashboard": render_dashboard,
        "ask_ai": render_ask_ai,
        "notes": render_notes_page,
        "visuals": render_visual_studio,
        "quiz": render_quiz_page,
        "planner": render_planner_page,
        "analytics": render_analytics_page,
        "rewards": render_rewards_page,
        "settings": render_settings_page,
    }
    page_handlers[selected_page](user)


if __name__ == "__main__":
    main()
