"""Pipeline View — Gradient track with stage nodes (Gradient Agentic theme)."""

from __future__ import annotations

import streamlit as st
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS

STAGES = [
    {"key": "research",  "label": "Research"},
    {"key": "proposal",  "label": "Proposal"},
    {"key": "invoice",   "label": "Invoice"},
    {"key": "analysis",  "label": "Analysis"},
]


def _status_dot(stage_key: str, status: str) -> str:
    """Return HTML for a pipeline node dot."""
    ag = AGENT_GRADIENTS[stage_key]

    if status == "complete":
        return (
            f'<div style="width:40px;height:40px;border-radius:50%;'
            f'background:{ag["gradient"]};display:flex;align-items:center;'
            f'justify-content:center;font-size:1.05rem;'
            f'box-shadow:0 0 12px {ag["color_a"]}40;">✅</div>'
        )
    elif status == "running":
        return (
            f'<div class="sf-pipeline-dot running" style="width:40px;height:40px;border-radius:50%;'
            f'background:{ag["gradient"]};display:flex;align-items:center;'
            f'justify-content:center;font-size:1.05rem;'
            f'animation:sf-pulse 2s ease-in-out infinite;'
            f'box-shadow:0 0 18px {ag["color_a"]}60;">{ag["icon"]}</div>'
        )
    elif status == "error":
        return (
            f'<div style="width:40px;height:40px;border-radius:50%;'
            f'background:{C.DANGER};display:flex;align-items:center;'
            f'justify-content:center;font-size:1.05rem;">❌</div>'
        )
    else:  # idle
        return (
            f'<div style="width:40px;height:40px;border-radius:50%;'
            f'background:{C.SURFACE};border:2px solid {C.BORDER};'
            f'display:flex;align-items:center;justify-content:center;'
            f'font-size:1rem;color:{C.TEXT_DIM};">{ag["idle_icon"]}</div>'
        )


def _connector(left_status: str, right_key: str) -> str:
    """Return HTML for a connector line between two nodes."""
    if left_status == "complete":
        ag = AGENT_GRADIENTS[right_key]
        return (
            f'<div style="flex:1;height:3px;min-width:16px;border-radius:2px;'
            f'background:{ag["gradient"]};'
            f'box-shadow:0 0 6px {ag["color_a"]}30;"></div>'
        )
    return (
        f'<div style="flex:1;height:2px;min-width:16px;'
        f'background:{C.BORDER};border-radius:1px;"></div>'
    )


def _compute_progress(pipeline_status: dict) -> float:
    """Compute overall pipeline progress (0.0 to 1.0)."""
    stage_keys = ["research", "proposal", "invoice", "analysis"]
    completed = sum(1 for k in stage_keys if pipeline_status.get(k) == "complete")
    running = sum(0.5 for k in stage_keys if pipeline_status.get(k) == "running")
    return (completed + running) / len(stage_keys)


def render_pipeline(pipeline_status: dict):
    """Render the horizontal pipeline progress tracker with gradient nodes.

    Args:
        pipeline_status: Dict with keys 'research', 'proposal', 'invoice', 'analysis'
                        and values 'idle', 'running', 'complete', or 'error'
    """
    nodes_html = ""
    for i, stage in enumerate(STAGES):
        key = stage["key"]
        status = pipeline_status.get(key, "idle")
        ag = AGENT_GRADIENTS[key]

        # Label colour
        if status == "complete":
            label_color = ag["color_a"]
        elif status == "running":
            label_color = C.TEXT
        else:
            label_color = C.TEXT_DIM

        # Node
        nodes_html += f"""
        <div style="display:flex;flex-direction:column;align-items:center;gap:6px;">
            {_status_dot(key, status)}
            <span style="font-size:0.65rem;font-weight:600;letter-spacing:0.08em;
                         text-transform:uppercase;color:{label_color};">
                {stage["label"]}
            </span>
        </div>
        """

        # Connector (between nodes, not after last)
        if i < len(STAGES) - 1:
            nodes_html += _connector(status, STAGES[i + 1]["key"])

    # Status text
    done = sum(1 for s in STAGES if pipeline_status.get(s["key"]) == "complete")
    running = any(pipeline_status.get(s["key"]) == "running" for s in STAGES)

    if done == 4:
        status_text = "Complete"
        status_color = C.SUCCESS
    elif running:
        status_text = f"Stage {done + 1}/4"
        status_color = C.TEXT
    else:
        status_text = "Idle"
        status_color = C.TEXT_DIM

    st.markdown(
        f"""
        <div style="
            background: {C.SURFACE};
            border: 1px solid {C.BORDER};
            border-radius: 16px;
            padding: 20px 24px 16px 24px;
            margin-bottom: 8px;
        ">
            <div style="display:flex;align-items:center;justify-content:space-between;
                        margin-bottom:14px;">
                <span style="font-size:0.65rem;text-transform:uppercase;letter-spacing:0.1em;
                             color:{C.TEXT_MUTED};font-weight:600;">Pipeline Status</span>
                <span style="font-size:0.65rem;font-weight:600;color:{status_color};
                             letter-spacing:0.05em;">{status_text}</span>
            </div>
            <div style="display:flex;align-items:center;justify-content:center;gap:8px;">
                {nodes_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
