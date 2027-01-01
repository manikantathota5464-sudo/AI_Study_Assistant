"""
views/visual_studio.py - Page 4: Visual Learning Studio with interactive flowcharts,
concept maps, mind maps, charts, step-by-step visuals, and subject-matched Three.js 3D models.
"""

import json

import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from database import User, VisualArtifact, get_db
from llm import LLMError
from services.gamification import record_learning_activity
from services.visuals_service import (
    build_3d_model_html,
    build_interactive_concept_map_html,
    render_flowchart_png,
    render_mind_map_png,
    suggest_3d_model_for_subject,
)
from tools import generate_visual_explanation
from views.ui_helpers import queue_celebrations, render_empty_state


def render_visual_studio(user: User) -> None:
    st.title("🎨 Visual Learning Studio")
    st.caption("Explore interactive flowcharts, concept maps, mind maps, charts, step-by-step guides, and subject-relevant 3D models.")

    tab_ai, tab_3d = st.tabs(["🧠 AI Visual Breakdown", "🧊 Interactive 3D Lab"])

    with tab_ai:
        with st.form("visual_gen_form"):
            c1, c2 = st.columns([1.6, 3])
            with c1:
                subject = st.text_input("Subject", value=user.default_subject)
            with c2:
                topic = st.text_input("Topic", placeholder="e.g., Water Cycle, Binary Search, Human Heart, Chemical Bonding")
            go_btn = st.form_submit_button("Generate Visuals", type="primary")

        if go_btn:
            if not topic.strip():
                st.warning("Please enter a topic to visualize.")
            else:
                try:
                    with st.spinner("Designing interactive visuals with Gemini..."):
                        data = generate_visual_explanation(subject=subject, topic=topic)
                    with get_db() as session:
                        session.add(
                            VisualArtifact(
                                user_id=user.id,
                                subject=subject.strip() or "General",
                                topic=topic.strip(),
                                visual_type="visual_pack",
                                content_json=json.dumps(data),
                            )
                        )
                        celebrations = record_learning_activity(
                            session, user.id, "visual", subject.strip() or "General", 4, "visual_created",
                            description=f"Created visual study pack for {topic.strip()}", topic=topic.strip(),
                        )
                    st.session_state["active_visual"] = {"subject": subject, "topic": topic, "data": data}
                    queue_celebrations(celebrations)
                    st.rerun()
                except (ValueError, LLMError) as exc:
                    st.error(str(exc))

        active = st.session_state.get("active_visual")
        if not active:
            render_empty_state(
                "🎨",
                "Generate your first visual breakdown",
                "Enter any subject & topic above to build flowcharts, concept maps, mind maps, charts, and step-by-step explanations.",
            )
        else:
            data = active["data"]
            st.subheader(data.get("title") or active["topic"])
            if data.get("summary"):
                st.write(data["summary"])

            t_flow, t_concept, t_mind, t_chart, t_steps = st.tabs(
                ["Flowchart", "Concept Map", "Mind Map", "Interactive Chart", "Step-by-Step"]
            )
            with t_flow:
                steps = data.get("flowchart_steps") or []
                if steps:
                    st.image(render_flowchart_png(data.get("title", active["topic"]), steps), use_container_width=True)
                else:
                    st.info("No flowchart steps returned.")

            with t_concept:
                cmap = data.get("concept_map") or {}
                nodes = cmap.get("nodes") or []
                edges = cmap.get("edges") or []
                if nodes:
                    html_map = build_interactive_concept_map_html(data.get("title", active["topic"]), nodes, edges)
                    components.html(html_map, height=490, scrolling=False)
                else:
                    st.info("No concept map nodes returned.")

            with t_mind:
                branches = data.get("mind_map") or []
                if branches:
                    st.image(render_mind_map_png(data.get("title", active["topic"]), branches), use_container_width=True)
                else:
                    st.info("No mind map branches returned.")

            with t_chart:
                cdata = data.get("chart_data") or {}
                labels = cdata.get("labels") or []
                values = cdata.get("values") or []
                if labels and values:
                    n = min(len(labels), len(values))
                    chart_type = str(cdata.get("chart_type") or "bar").lower()
                    x_vals = [str(x) for x in labels[:n]]
                    y_vals = []
                    for v in values[:n]:
                        try:
                            y_vals.append(float(v))
                        except (TypeError, ValueError):
                            y_vals.append(0.0)
                    if chart_type == "pie":
                        fig = px.pie(names=x_vals, values=[max(0.01, v) for v in y_vals], title=cdata.get("title", "Chart"))
                    elif chart_type == "line":
                        fig = px.line(x=x_vals, y=y_vals, markers=True, title=cdata.get("title", "Chart"),
                                      labels={"x": cdata.get("x_label", ""), "y": cdata.get("y_label", "Value")})
                    else:
                        fig = px.bar(x=x_vals, y=y_vals, color=x_vals, title=cdata.get("title", "Chart"),
                                     labels={"x": cdata.get("x_label", ""), "y": cdata.get("y_label", "Value")}, text_auto=True)
                    fig.update_layout(height=380, showlegend=(chart_type == "pie"))
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No chart data returned.")

            with t_steps:
                sbs = data.get("step_by_step") or []
                if sbs:
                    for idx, item in enumerate(sbs, 1):
                        if isinstance(item, dict):
                            st.markdown(
                                f"""
                                <div class="step-card">
                                    <strong>Step {idx}: {item.get('step', '')}</strong><br/>
                                    <span>{item.get('explanation', '')}</span><br/>
                                    <em style="font-size:0.85rem;opacity:0.8;">Takeaway: {item.get('key_takeaway', '')}</em>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                else:
                    st.info("No step-by-step explanation returned.")

            # Contextual relevant 3D model hint right below visuals
            suggested = suggest_3d_model_for_subject(active["subject"], active["topic"])
            st.caption(f"💡 Relevant 3D Lab model for **{active['subject']}**: `{suggested.replace('_', ' ').title()}` (switch to the **Interactive 3D Lab** tab to explore it!).")

    with tab_3d:
        st.markdown("Pick a **subject-relevant interactive 3D educational model** (powered by Three.js). Drag to rotate and scroll to zoom.")
        c1, c2 = st.columns(2)
        with c1:
            model_labels = {
                "solar_system": "🌌 Solar System (Astronomy)",
                "human_anatomy": "🧬 Animal Cell & Anatomy (Biology)",
                "molecule": "⚗️ Molecular Structures (Chemistry)",
                "geometry": "📐 3D Geometry Solids (Mathematics)",
                "physics": "⚛️ 3D Physics Demonstrations (Physics)",
            }
            chosen_model = st.selectbox(
                "Educational 3D Subject",
                options=list(model_labels.keys()),
                format_func=lambda k: model_labels[k],
            )
        with c2:
            variants = {
                "solar_system": ["Orbit Simulation"],
                "human_anatomy": ["Animal Cell Organelles"],
                "molecule": ["Water (H2O)", "Methane (CH4)", "Carbon Dioxide (CO2)", "Benzene (C6H6)"],
                "geometry": ["Cube", "Sphere", "Cone", "Cylinder", "Pyramid", "Torus"],
                "physics": ["Projectile Motion", "Electromagnetic Wave"],
            }
            chosen_variant = st.selectbox("Model Variant", variants[chosen_model])

        model_html = build_3d_model_html(chosen_model, variant=chosen_variant)
        components.html(model_html, height=455, scrolling=False)
        st.info("Tip: Drag with your mouse to rotate the 3D object from every angle, and scroll to zoom in or out.")
