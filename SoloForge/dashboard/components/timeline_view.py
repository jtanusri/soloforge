"""Timeline View — Dark terminal-style event timeline (Gradient Agentic theme)."""

from __future__ import annotations

import streamlit as st
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS

AGENT_LABELS = {
    "research": "Researcher",
    "proposal": "Writer",
    "invoice": "Invoicer",
    "analysis": "Analyst",
    "SoloForge": "System",
}

AGENT_COLORS = {
    "research": AGENT_GRADIENTS["research"]["color_a"],
    "proposal": AGENT_GRADIENTS["proposal"]["color_a"],
    "invoice": AGENT_GRADIENTS["invoice"]["color_a"],
    "analysis": AGENT_GRADIENTS["analysis"]["color_a"],
    "SoloForge": "#06B6D4",
}

AGENT_EMOJIS = {
    "research": "🔍",
    "proposal": "✍️",
    "invoice": "🧾",
    "analysis": "📊",
    "SoloForge": "🔥",
}


def render_timeline(timeline_events: list):
    """Render the pipeline timeline in a dark terminal container.

    Args:
        timeline_events: List of event dicts with keys:
            - timestamp, agent, description, status, emoji
    """
    # Section header
    st.markdown(
        f"""
        <div style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;
                    color:{C.TEXT_MUTED};font-weight:600;margin:0 0 8px 0;">
            Pipeline Timeline
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not timeline_events:
        st.markdown(
            f"""
            <div class="sf-terminal" style="
                background:#0D0D12;border:1px solid {C.BORDER};border-radius:12px;
                padding:24px;text-align:center;
                font-family:'JetBrains Mono','SF Mono','Fira Code',monospace;
            ">
                <div style="color:{C.TEXT_DIM};font-size:0.8rem;">
                    &gt; Waiting for pipeline start...
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Build timeline entries
    entries = ""
    for event in timeline_events:
        ts = event.get("timestamp", "")
        agent_key = event.get("agent", "")
        desc = event.get("description", event.get("event", ""))
        status = event.get("status", "complete")
        emoji = event.get("emoji", "●")

        label = AGENT_LABELS.get(agent_key, agent_key)
        color = AGENT_COLORS.get(agent_key, C.TEXT_MUTED)
        agent_emoji = AGENT_EMOJIS.get(agent_key, "")

        if status == "complete":
            status_icon = "✅"
        elif status == "running":
            status_icon = "🔄"
        else:
            status_icon = "⬜"

        entries += f"""
        <div style="padding:4px 0;border-bottom:1px solid {C.BORDER};">
            <span style="color:{C.TEXT_DIM};font-size:0.75rem;">{ts}</span>
            <span style="margin:0 4px;">{status_icon}</span>
            <span style="color:{color};font-weight:600;font-size:0.8rem;">{label}</span>
            <span style="margin:0 2px;">{agent_emoji}</span>
            <span style="color:{C.TEXT_MUTED};font-size:0.8rem;">— {emoji} {desc}</span>
        </div>
        """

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
            {len(timeline_events)} events
        </div>
        """,
        unsafe_allow_html=True,
    )
