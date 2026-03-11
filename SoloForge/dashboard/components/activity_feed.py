"""Activity Feed — Combined timeline + agent logs in a right-side panel.

This replaces the separate timeline_view.py and agent_logs.py in the layout.
Rendered as a single scrollable dark panel on the right side of the dashboard.
"""

from __future__ import annotations

import html as _html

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

# Name-based colour mapping for agent logs (which use full agent names)
_LOG_AGENT_COLORS = {
    "Lead Research Analyst": AGENT_GRADIENTS["research"]["color_a"],
    "Proposal Writer": AGENT_GRADIENTS["proposal"]["color_a"],
    "Invoice Manager": AGENT_GRADIENTS["invoice"]["color_a"],
    "Revenue Analyst": AGENT_GRADIENTS["analysis"]["color_a"],
    "SoloForge": "#06B6D4",
}


def render_activity_feed(timeline_events: list, agent_logs: list, is_running: bool = False):
    """Render the combined Activity Feed panel.

    Args:
        timeline_events: List of timeline event dicts
        agent_logs:      List of agent log dicts
        is_running:      Whether the pipeline is currently running
    """
    # ── Panel header ──
    running_dot = (
        f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;'
        f'background:{C.SUCCESS};margin-right:6px;animation:sf-pulse 2s infinite;"></span>'
        if is_running else
        f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;'
        f'background:{C.TEXT_DIM};margin-right:6px;"></span>'
    )

    st.markdown(
        f"""
        <div style="
            display:flex;align-items:center;justify-content:space-between;
            margin-bottom:12px;
        ">
            <div style="display:flex;align-items:center;">
                {running_dot}
                <span style="font-size:0.75rem;text-transform:uppercase;letter-spacing:0.1em;
                             color:{C.TEXT};font-weight:700;">Activity Feed</span>
            </div>
            <span style="font-size:0.65rem;color:{C.TEXT_DIM};">
                {len(timeline_events)} events
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Empty state ──
    if not timeline_events and not agent_logs:
        st.markdown(
            f"""
            <div style="
                background:#0D0D12;border:1px solid {C.BORDER};border-radius:12px;
                padding:32px 16px;text-align:center;
                font-family:'JetBrains Mono','SF Mono',monospace;
            ">
                <div style="font-size:1.2rem;margin-bottom:8px;opacity:0.5;">📡</div>
                <div style="color:{C.TEXT_DIM};font-size:0.75rem;">
                    Waiting for pipeline start...
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # ── Build feed entries HTML ──
    feed_entries = ""
    for event in timeline_events:
        ts = _html.escape(str(event.get("timestamp", "")))
        agent_key = event.get("agent", "")
        desc = _html.escape(str(event.get("description", event.get("event", ""))))
        status = event.get("status", "complete")
        emoji = _html.escape(str(event.get("emoji", "●")))

        label = _html.escape(AGENT_LABELS.get(agent_key, agent_key))
        color = AGENT_COLORS.get(agent_key, C.TEXT_MUTED)

        if status == "complete":
            status_icon = "✅"
        elif status == "running":
            status_icon = "🔄"
        else:
            status_icon = "⬜"

        feed_entries += f"""
        <div style="padding:6px 0;border-bottom:1px solid {C.BORDER}22;">
            <div style="display:flex;align-items:flex-start;gap:8px;">
                <span style="font-size:0.9rem;flex-shrink:0;margin-top:1px;">{status_icon}</span>
                <div style="flex:1;min-width:0;">
                    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                        <span style="color:{color};font-weight:600;font-size:0.75rem;">
                            {label}
                        </span>
                        <span style="color:{C.TEXT_DIM};font-size:0.65rem;">{ts}</span>
                    </div>
                    <div style="color:{C.TEXT_MUTED};font-size:0.75rem;margin-top:2px;
                                line-height:1.3;">
                        {emoji} {desc}
                    </div>
                </div>
            </div>
        </div>
        """

    # Render feed via components.html (iframe) to bypass Streamlit's HTML sanitizer
    feed_height = min(max(len(timeline_events) * 52, 100), 480)
    feed_html = f"""<!DOCTYPE html><html><head><style>
    html,body{{margin:0;padding:0;background:{C.BG};overflow:hidden;
        font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif;}}
    ::-webkit-scrollbar{{width:6px;}}
    ::-webkit-scrollbar-track{{background:#0D0D12;}}
    ::-webkit-scrollbar-thumb{{background:{C.BORDER};border-radius:3px;}}
    ::-webkit-scrollbar-thumb:hover{{background:#4A4A5A;}}
    </style></head><body>
    <div style="background:#0D0D12;border:1px solid {C.BORDER};border-radius:12px;
        padding:8px 12px;max-height:{feed_height - 4}px;overflow-y:auto;">
        {feed_entries}
    </div>
    </body></html>"""

    import streamlit.components.v1 as components
    components.html(feed_html, height=feed_height, scrolling=False)

    # ── Agent Logs section (collapsed by default, below timeline) ──
    if agent_logs:
        with st.expander(f"📋 Agent Logs ({len(agent_logs)})", expanded=False):
            log_entries = ""
            for entry in agent_logs:
                agent = _html.escape(str(entry.get("agent", "Unknown")))
                color = _LOG_AGENT_COLORS.get(entry.get("agent", ""), C.TEXT_MUTED)
                timestamp = _html.escape(str(entry.get("timestamp", "")))
                message = _html.escape(str(entry.get("message", "")))

                log_entries += (
                    f'<div style="padding:3px 0;border-bottom:1px solid {C.BORDER}22;">'
                    f'  <span style="color:{C.TEXT_DIM};font-size:0.7rem;">{timestamp}</span> '
                    f'  <span style="color:{color};font-weight:600;font-size:0.7rem;">[{agent}]</span> '
                    f'  <span style="color:#9CA3AF;font-size:0.7rem;">{message}</span>'
                    f'</div>'
                )

            log_height = min(max(len(agent_logs) * 28, 60), 250)
            log_html = f"""<!DOCTYPE html><html><head><style>
            html,body{{margin:0;padding:0;background:{C.BG};overflow:hidden;
                font-family:'JetBrains Mono','SF Mono','Fira Code',monospace;}}
            ::-webkit-scrollbar{{width:6px;}}
            ::-webkit-scrollbar-track{{background:#0D0D12;}}
            ::-webkit-scrollbar-thumb{{background:{C.BORDER};border-radius:3px;}}
            </style></head><body>
            <div style="background:#0D0D12;border:1px solid {C.BORDER};border-radius:8px;
                padding:8px 10px;max-height:{log_height - 4}px;overflow-y:auto;">
                {log_entries}
            </div>
            </body></html>"""

            components.html(log_html, height=log_height, scrolling=False)
