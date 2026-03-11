"""Agent Logs — Dark terminal-style execution log (Gradient Agentic theme)."""

from __future__ import annotations

import streamlit as st
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS

# Colour mapping for agent names
AGENT_COLORS = {
    "Lead Research Analyst": AGENT_GRADIENTS["research"]["color_a"],
    "Proposal Writer": AGENT_GRADIENTS["proposal"]["color_a"],
    "Invoice Manager": AGENT_GRADIENTS["invoice"]["color_a"],
    "Revenue Analyst": AGENT_GRADIENTS["analysis"]["color_a"],
    "SoloForge": "#06B6D4",
}


def render_agent_logs(logs: list[dict]):
    """Render the agent execution log in a dark terminal container.

    Args:
        logs: List of log dicts with 'timestamp', 'agent', 'message' keys
    """
    # Section header
    st.markdown(
        f"""
        <div style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;
                    color:{C.TEXT_MUTED};font-weight:600;margin:0 0 8px 0;">
            Agent Activity Log
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not logs:
        st.markdown(
            f"""
            <div style="
                background:#0D0D12;border:1px solid {C.BORDER};border-radius:12px;
                padding:24px;text-align:center;
                font-family:'JetBrains Mono','SF Mono','Fira Code',monospace;
            ">
                <div style="color:{C.TEXT_DIM};font-size:0.8rem;">
                    &gt; Awaiting pipeline execution...
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Build log entries
    entries = ""
    for entry in logs:
        agent = entry.get("agent", "Unknown")
        color = AGENT_COLORS.get(agent, C.TEXT_MUTED)
        timestamp = entry.get("timestamp", "")
        message = entry.get("message", "")

        entries += (
            f'<div style="padding:3px 0;border-bottom:1px solid {C.BORDER};">'
            f'  <span style="color:{C.TEXT_DIM};font-size:0.75rem;">{timestamp}</span> '
            f'  <span style="color:{color};font-weight:600;font-size:0.8rem;">[{agent}]</span> '
            f'  <span style="color:#9CA3AF;font-size:0.8rem;">{message}</span>'
            f'</div>'
        )

    st.markdown(
        f"""
        <div style="
            background: #0D0D12;
            border: 1px solid {C.BORDER};
            border-radius: 12px;
            padding: 12px 16px;
            max-height: 350px;
            overflow-y: auto;
            font-family: 'JetBrains Mono', 'SF Mono', 'Fira Code', monospace;
        ">
            {entries}
        </div>
        <div style="font-size:0.7rem;color:{C.TEXT_DIM};margin-top:4px;text-align:right;">
            {len(logs)} log entries
        </div>
        """,
        unsafe_allow_html=True,
    )
