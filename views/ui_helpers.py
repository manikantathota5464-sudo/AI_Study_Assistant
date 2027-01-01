"""
views/ui_helpers.py - Shared modern styling, cards, empty states, and celebration popups.
"""

import streamlit as st


def inject_custom_css() -> None:
    """Apply consistent, accessible educational dashboard styling."""
    st.markdown(
        """
        <style>
        .metric-card {
            background: linear-gradient(135deg, rgba(79,70,229,0.08), rgba(14,165,233,0.06));
            border: 1px solid rgba(99,102,241,0.22);
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 10px;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        .metric-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 18px rgba(79,70,229,0.12);
        }
        .metric-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            opacity: 0.75;
            margin-bottom: 4px;
        }
        .metric-value {
            font-size: 1.75rem;
            font-weight: 800;
            line-height: 1.15;
            color: #4F46E5;
        }
        .metric-sub {
            font-size: 0.8rem;
            opacity: 0.7;
            margin-top: 4px;
        }
        .badge-card {
            border: 1px solid rgba(148,163,184,0.32);
            border-radius: 14px;
            padding: 16px;
            text-align: center;
            height: 100%;
            transition: transform 0.15s ease;
        }
        .badge-unlocked {
            background: linear-gradient(145deg, rgba(16,185,129,0.12), rgba(79,70,229,0.08));
            border-color: rgba(16,185,129,0.55);
        }
        .badge-locked {
            opacity: 0.58;
            filter: grayscale(0.45);
        }
        .empty-state {
            border: 1.5px dashed rgba(148,163,184,0.45);
            border-radius: 14px;
            padding: 28px 20px;
            text-align: center;
            margin: 12px 0;
        }
        .celebration-banner {
            background: linear-gradient(90deg, #4F46E5, #0EA5E9, #10B981);
            color: #FFFFFF;
            padding: 14px 18px;
            border-radius: 12px;
            font-weight: 600;
            margin: 10px 0;
            animation: popIn 0.35s ease;
        }
        @keyframes popIn {
            0% { transform: scale(0.95); opacity: 0; }
            100% { transform: scale(1); opacity: 1; }
        }
        .step-card {
            border-left: 4px solid #4F46E5;
            background: rgba(79,70,229,0.05);
            padding: 12px 16px;
            border-radius: 0 10px 10px 0;
            margin-bottom: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str, sub: str = "", accent: str = "#4F46E5") -> None:
    """Render a clean KPI card."""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value" style="color:{accent};">{value}</div>
            <div class="metric-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(icon: str, title: str, message: str) -> None:
    """Render a friendly empty-state panel."""
    st.markdown(
        f"""
        <div class="empty-state">
            <div style="font-size:2rem;margin-bottom:6px;">{icon}</div>
            <div style="font-weight:700;font-size:1.05rem;margin-bottom:4px;">{title}</div>
            <div style="font-size:0.9rem;opacity:0.78;">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def queue_celebrations(messages: list[str]) -> None:
    """Save celebrations in session state so they remain visible after st.rerun()."""
    if not messages:
        return
    existing = st.session_state.setdefault("pending_celebrations", [])
    existing.extend(messages)


def display_pending_celebrations(animations_enabled: bool = True) -> None:
    """Display queued achievement popups and optional confetti balloons."""
    msgs = st.session_state.pop("pending_celebrations", [])
    if not msgs:
        return

    if animations_enabled:
        st.balloons()
    for msg in msgs:
        if animations_enabled:
            st.markdown(f'<div class="celebration-banner">{msg}</div>', unsafe_allow_html=True)
        else:
            st.success(msg)
