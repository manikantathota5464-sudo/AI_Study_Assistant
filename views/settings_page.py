"""
views/settings_page.py - Page 9: Settings, profile, timezone, animations toggle & Gemini connection test.
"""

import streamlit as st

import config
from database import User, get_db
from llm import test_connection
from services.auth_service import get_user_local_date, update_user_settings


def render_settings_page(user: User) -> None:
    st.title("⚙️ Settings")
    st.caption("Manage your study profile, daily goal, local timezone for accurate streaks, accessibility preferences, and Gemini API status.")

    tab_profile, tab_ai = st.tabs(["👤 Profile & Preferences", "🤖 Gemini AI Connection"])

    with tab_profile:
        with st.form("settings_form"):
            full_name = st.text_input("Full Name", value=user.full_name)
            default_subject = st.text_input("Default Subject", value=user.default_subject)
            daily_goal = st.number_input(
                "Daily Study Goal (minutes)",
                min_value=15,
                max_value=600,
                value=user.daily_goal_minutes,
                step=15,
            )
            tz_options = config.DEFAULT_TIMEZONES
            tz_idx = tz_options.index(user.timezone) if user.timezone in tz_options else 0
            timezone = st.selectbox(
                "Timezone (used for accurate local-date streaks)",
                options=tz_options,
                index=tz_idx,
            )
            animations = st.checkbox(
                "Enable celebration animations (balloons & confetti banners)",
                value=user.animations_enabled,
            )
            save_btn = st.form_submit_button("Save Settings", type="primary")

        if save_btn:
            with get_db() as session:
                ok, msg = update_user_settings(
                    session=session,
                    user_id=user.id,
                    full_name=full_name,
                    daily_goal_minutes=int(daily_goal),
                    timezone=timezone,
                    animations_enabled=animations,
                    default_subject=default_subject,
                )
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

        st.info(f"Your current local calendar date for streak tracking is: **{get_user_local_date(user.timezone)}** (`{user.timezone}`).")

    with tab_ai:
        st.subheader("Google Gemini API Status")
        is_ready, status_msg = config.validate_config()
        if is_ready:
            st.success(status_msg)
        else:
            st.warning(status_msg)

        st.write(f"**Configured Model:** `{config.GEMINI_MODEL}`")
        st.write(f"**Temperature:** `{config.GEMINI_TEMPERATURE}`")
        st.write("**API Key Source:** Environment variable `GEMINI_API_KEY` (`.env` locally or Render Environment Variables) — never displayed or exposed.")

        if st.button("Test Gemini Connection", type="primary"):
            with st.spinner("Testing live Gemini API connection..."):
                ok, test_msg = test_connection()
            if ok:
                st.success(test_msg)
            else:
                st.error(test_msg)
