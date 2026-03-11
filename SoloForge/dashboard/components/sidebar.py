"""Sidebar component — Lead input form + configuration (Gradient Agentic theme)."""

from __future__ import annotations

import streamlit as st
from soloforge.dashboard.components.theme import C


def render_sidebar() -> tuple[str, str]:
    """Render the sidebar with lead input and config.

    Returns:
        (lead_input, run_clicked): The lead input text and whether Run was clicked
    """
    with st.sidebar:
        # ─── Brand header with gradient ───────────────
        st.markdown(
            f"""
            <div style="text-align:center; padding: 12px 0 8px 0;">
                <div style="font-size: 2.4rem; margin-bottom: 2px;">🔥</div>
                <div style="
                    font-size: 1.5rem;
                    font-weight: 800;
                    letter-spacing: -0.02em;
                    background: linear-gradient(135deg, {C.ANALYSIS_A}, {C.ANALYSIS_B});
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    background-clip: text;
                ">SoloForge</div>
                <div style="
                    font-size: 0.7rem;
                    text-transform: uppercase;
                    letter-spacing: 0.15em;
                    color: {C.TEXT_MUTED};
                    margin-top: 2px;
                    font-weight: 600;
                ">Autonomous COO</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Gradient divider
        st.markdown(
            f"""
            <div style="
                height: 2px;
                background: linear-gradient(90deg, transparent, {C.ANALYSIS_A}, {C.ANALYSIS_B}, transparent);
                margin: 8px 0 16px 0;
                border-radius: 1px;
            "></div>
            """,
            unsafe_allow_html=True,
        )

        # ─── Lead Input ─────────────────────────────
        st.markdown(
            f"""
            <div style="
                font-size: 0.7rem;
                text-transform: uppercase;
                letter-spacing: 0.1em;
                color: {C.TEXT_MUTED};
                font-weight: 600;
                margin-bottom: 6px;
            ">New Lead</div>
            """,
            unsafe_allow_html=True,
        )

        lead_input = st.text_area(
            "Lead Information",
            placeholder=(
                "Paste a lead email, LinkedIn URL, or describe what you need:\n\n"
                "Examples:\n"
                "- jane.smith@technova.io\n"
                "- Chase upsell with past client Sarah Chen\n"
                "- VP Engineering at Series B startup, needs CI/CD help"
            ),
            height=150,
            key="lead_input_area",
            label_visibility="collapsed",
        )

        run_clicked = st.button(
            "🚀  Launch Pipeline",
            type="primary",
            use_container_width=True,
            disabled=not lead_input,
        )

        # Gradient divider
        st.markdown(
            f"""
            <div style="
                height: 1px;
                background: linear-gradient(90deg, transparent, {C.BORDER}, transparent);
                margin: 16px 0;
            "></div>
            """,
            unsafe_allow_html=True,
        )

        # ─── Configuration ───────────────────────────
        st.markdown(
            f"""
            <div style="
                font-size: 0.7rem;
                text-transform: uppercase;
                letter-spacing: 0.1em;
                color: {C.TEXT_MUTED};
                font-weight: 600;
                margin-bottom: 6px;
            ">Configuration</div>
            """,
            unsafe_allow_html=True,
        )

        mock_mode = st.toggle(
            "Mock Mode (Demo)",
            value=True,
            help="When enabled, uses realistic fake data instead of real API calls",
        )
        # Update settings at runtime
        if mock_mode != st.session_state.get("mock_mode", True):
            st.session_state.mock_mode = mock_mode
            from soloforge.config.settings import settings
            settings.use_mock_tools = mock_mode

        st.markdown(
            f"""
            <div style="
                height: 1px;
                background: linear-gradient(90deg, transparent, {C.BORDER}, transparent);
                margin: 16px 0;
            "></div>
            """,
            unsafe_allow_html=True,
        )

        # ─── Recent Runs ────────────────────────────
        st.markdown(
            f"""
            <div style="
                font-size: 0.7rem;
                text-transform: uppercase;
                letter-spacing: 0.1em;
                color: {C.TEXT_MUTED};
                font-weight: 600;
                margin-bottom: 8px;
            ">Recent Runs</div>
            """,
            unsafe_allow_html=True,
        )
        run_history = st.session_state.get("_shared", {}).get("run_history", [])
        if run_history:
            for run in reversed(run_history[-5:]):
                status_icon = {
                    "running": "🔄",
                    "complete": "✅",
                    "error": "❌",
                }.get(run.get("status", ""), "⏳")
                lead_text = run.get("lead", "Unknown")[:40]
                st.markdown(
                    f"""
                    <div style="
                        padding: 6px 10px;
                        background: {C.SURFACE};
                        border: 1px solid {C.BORDER};
                        border-radius: 6px;
                        margin-bottom: 4px;
                        font-size: 0.8rem;
                        color: {C.TEXT};
                    ">{status_icon} {lead_text}</div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                f"""
                <div style="
                    padding: 12px;
                    text-align: center;
                    color: {C.TEXT_DIM};
                    font-size: 0.8rem;
                    border: 1px dashed {C.BORDER};
                    border-radius: 8px;
                ">No runs yet — enter a lead above</div>
                """,
                unsafe_allow_html=True,
            )

        # Footer
        st.markdown(
            f"""
            <div style="
                height: 1px;
                background: linear-gradient(90deg, transparent, {C.BORDER}, transparent);
                margin: 16px 0 12px 0;
            "></div>
            <div style="
                text-align: center;
                font-size: 0.65rem;
                color: {C.TEXT_DIM};
                letter-spacing: 0.05em;
            ">CrewAI &middot; Composio &middot; Snowflake &middot; Skyfire</div>
            """,
            unsafe_allow_html=True,
        )

    return lead_input, run_clicked
