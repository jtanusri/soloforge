"""Agent Cards — Per-agent activity cards with dynamic highlighting.

Each agent has a unique gradient identity. Cards dynamically highlight
based on agent progress state: idle (dimmed), running (glowing border +
shimmer + elevated), complete (success accent), error (red accent).
"""

from __future__ import annotations

import streamlit as st
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS

# ─── Agent Definitions (derive from theme) ────────────────────────

AGENTS = [
    {"key": k, "name": v["label"], "icon": v["icon"], "idle_icon": v["idle_icon"],
     "color_a": v["color_a"], "color_b": v["color_b"], "gradient": v["gradient"]}
    for k, v in AGENT_GRADIENTS.items()
]


# ─── Stage-specific output renderers ──────────────────────────────


def _render_research_output(data: dict):
    """Render LeadDossier output."""
    confidence = data.get("confidence_score", 0)
    st.metric("Confidence", f"{confidence * 100:.0f}%" if confidence <= 1 else f"{confidence:.0f}%")

    st.markdown(
        f"**{data.get('name', 'N/A')}** — {data.get('role', '')}  \n"
        f"🏢 {data.get('company', 'N/A')} · {data.get('industry', '')}"
    )

    email = data.get("email", "")
    linkedin = data.get("linkedin_url", "")
    if email:
        st.caption(f"📧 {email}")
    if linkedin:
        st.caption(f"🔗 [LinkedIn Profile]({linkedin})")

    pain_points = data.get("pain_points", [])
    if pain_points:
        st.markdown("**Pain Points:**")
        for pp in pain_points:
            st.markdown(f"- {pp}")

    activity = data.get("recent_activity", [])
    if activity:
        st.markdown("**Recent Activity:**")
        for a in activity:
            st.markdown(f"- {a}")

    budget = data.get("budget_signals")
    if budget:
        st.caption(f"💰 Budget signals: {budget}")

    competitors = data.get("competitor_tools", [])
    if competitors:
        st.caption(f"🔧 Competitors: {', '.join(competitors)}")


def _render_proposal_output(data: dict):
    """Render Proposal output."""
    price = data.get("price", 0)
    st.metric("Proposed Price", f"${price:,.0f}")

    subject = data.get("subject", "")
    if subject:
        st.markdown(f"**Subject:** {subject}")

    scope = data.get("scope_summary", "")
    if scope:
        st.markdown(f"**Scope:** {scope}")

    deliverables = data.get("deliverables", [])
    if deliverables:
        st.markdown("**Deliverables:**")
        for d in deliverables:
            st.markdown(f"- {d}")

    weeks = data.get("timeline_weeks", 0)
    pid = data.get("proposal_id", "")
    st.caption(f"Timeline: {weeks} weeks | ID: {pid or 'N/A'}")

    body = data.get("body", "")
    if body:
        with st.container(height=200):
            st.markdown(body)


def _render_invoice_output(data: dict):
    """Render InvoiceRecord output."""
    amount = data.get("amount", 0)
    status = data.get("status", "draft")
    delta_color = "normal"
    if status in ("overdue", "cancelled"):
        delta_color = "inverse"
    st.metric("Invoice Amount", f"${amount:,.0f}", delta=f"Status: {status}", delta_color=delta_color)

    sf_id = data.get("skyfire_invoice_id", "")
    if sf_id:
        st.caption(f"🆔 Skyfire ID: {sf_id}")

    url = data.get("payment_url", "")
    if url:
        st.markdown(f"🔗 [Payment Link]({url})")

    approved = data.get("human_approved", False)
    st.caption(f"✅ Human Approved: {'Yes' if approved else 'No'}")

    client = data.get("lead_name", "")
    company = data.get("lead_company", "")
    if client or company:
        st.caption(f"👤 {client} at {company}")


def _render_analysis_output(data: dict):
    """Render RevenueSnapshot output."""
    c1, c2 = st.columns(2)
    with c1:
        st.metric("Revenue", f"${data.get('total_revenue', 0):,.0f}")
    with c2:
        cr = data.get("close_rate", 0)
        st.metric("Close Rate", f"{cr * 100:.0f}%")

    insights = data.get("insights", [])
    if insights:
        st.markdown("**Insights:**")
        for ins in insights:
            st.markdown(f"- {ins}")

    upsells = data.get("upsell_opportunities", [])
    if upsells:
        st.caption(f"🎯 {len(upsells)} upsell opportunities identified — see charts below")


# Dispatch table
_OUTPUT_RENDERERS = {
    "research": _render_research_output,
    "proposal": _render_proposal_output,
    "invoice": _render_invoice_output,
    "analysis": _render_analysis_output,
}

_OUTPUT_LABELS = {
    "research": "Lead Dossier",
    "proposal": "Proposal",
    "invoice": "Invoice",
    "analysis": "Revenue Analysis",
}


def _render_task_output(stage_key: str, output_data):
    """Render task output in an expander, dispatching to the right formatter."""
    if output_data is None:
        return

    label = _OUTPUT_LABELS.get(stage_key, stage_key.title())
    with st.expander(f"📋 View {label}", expanded=False):
        if isinstance(output_data, dict):
            renderer = _OUTPUT_RENDERERS.get(stage_key)
            if renderer:
                renderer(output_data)
            else:
                st.json(output_data)
        else:
            st.code(str(output_data), language=None)


# ─── Card rendering with dynamic highlighting ────────────────────


def _render_agent_card(agent: dict, activity: dict):
    """Render a single agent card with dynamic highlighting based on status.

    Compact card — no sub-tasks or progress bar (those live in Activity Feed).

    - idle:     Dimmed card, muted border, faded avatar
    - running:  Gradient border + glow shadow + shimmer overlay + elevated
    - complete: Agent icon highlighted green, success border + glow
    - error:    Red accent border
    """
    status = activity.get("status", "idle")
    action = activity.get("action", "")

    gradient = agent["gradient"]
    color_a = agent["color_a"]
    color_b = agent["color_b"]

    if status == "idle":
        card_html = f"""
        <div style="
            background: {C.SURFACE};
            border: 1px dashed {C.BORDER};
            border-radius: 14px;
            padding: 20px 12px;
            text-align: center;
            opacity: 0.55;
            transition: all 0.4s ease;
        ">
            <div style="font-size:2rem;line-height:1.2;filter:grayscale(60%);">{agent["idle_icon"]}</div>
            <div style="color:{C.TEXT_DIM};font-weight:600;font-size:0.78rem;
                        margin:8px 0 2px 0;letter-spacing:0.02em;">
                {agent["name"]}
            </div>
            <div style="color:{C.TEXT_DIM};font-size:0.68rem;margin-top:4px;">Waiting...</div>
        </div>
        """

    elif status == "running":
        # ACTIVE — gradient border, glow, shimmer + spinning ring around icon
        card_html = f"""
        <div style="
            position: relative;
            border-radius: 14px;
            padding: 2px;
            background: {gradient};
            box-shadow: 0 0 20px {color_a}35, 0 0 40px {color_a}15;
            animation: sf-pulse 3s ease-in-out infinite;
            transition: all 0.4s ease;
        ">
            <div class="sf-shimmer" style="
                background: {C.SURFACE};
                border-radius: 12px;
                padding: 20px 12px;
                text-align: center;
                position: relative;
                overflow: hidden;
            ">
                <div style="position:relative;display:inline-block;width:52px;height:52px;">
                    <div style="
                        position:absolute;inset:0;
                        border:2.5px solid transparent;
                        border-top-color:{color_a};
                        border-right-color:{color_b};
                        border-radius:50%;
                        animation: sf-spin 1s linear infinite;
                    "></div>
                    <div style="
                        position:absolute;inset:4px;
                        border:1.5px solid transparent;
                        border-bottom-color:{color_b};
                        border-left-color:{color_a};
                        border-radius:50%;
                        animation: sf-spin 1.8s linear infinite reverse;
                    "></div>
                    <div style="
                        position:absolute;inset:0;
                        display:flex;align-items:center;justify-content:center;
                        font-size:1.6rem;line-height:1;
                    ">{agent["icon"]}</div>
                </div>
                <div style="
                    background:{gradient};-webkit-background-clip:text;
                    -webkit-text-fill-color:transparent;background-clip:text;
                    font-weight:700;font-size:0.78rem;
                    margin:8px 0 2px 0;letter-spacing:0.02em;
                ">{agent["name"]}</div>
                <div style="color:{C.TEXT};font-size:0.68rem;margin-top:4px;font-weight:500;">
                    {action or "Working..."}
                </div>
            </div>
        </div>
        """

    elif status == "complete":
        card_html = f"""
        <div style="
            background: {C.SURFACE};
            border: 2px solid {C.SUCCESS};
            border-radius: 14px;
            padding: 20px 12px;
            text-align: center;
            box-shadow: 0 0 12px {C.SUCCESS}20;
            transition: all 0.4s ease;
        ">
            <div style="font-size:2rem;line-height:1.2;
                        filter:drop-shadow(0 0 6px {C.SUCCESS});">
                {agent["icon"]}
            </div>
            <div style="color:{C.SUCCESS};font-weight:600;font-size:0.78rem;
                        margin:8px 0 2px 0;letter-spacing:0.02em;">
                {agent["name"]}
            </div>
            <div style="color:{C.SUCCESS};font-size:0.68rem;margin-top:4px;">Complete!</div>
        </div>
        """

    else:  # error
        card_html = f"""
        <div style="
            background: {C.SURFACE};
            border: 2px solid {C.DANGER};
            border-radius: 14px;
            padding: 20px 12px;
            text-align: center;
            box-shadow: 0 0 12px {C.DANGER}20;
            transition: all 0.4s ease;
        ">
            <div style="font-size:2rem;line-height:1.2;">❌</div>
            <div style="color:{C.DANGER};font-weight:600;font-size:0.78rem;
                        margin:8px 0 2px 0;letter-spacing:0.02em;">
                {agent["name"]}
            </div>
            <div style="color:{C.DANGER};font-size:0.68rem;margin-top:4px;">
                {action or "Error"}
            </div>
        </div>
        """

    st.markdown(card_html, unsafe_allow_html=True)


# ─── Flow line (diagonal connector between 2×2 rows) ─────────────


def _render_flow_lines(agent_activity: dict):
    """Render a single SVG flow line between the two card rows.

    Uses ``streamlit.components.v1.html()`` because Streamlit's markdown
    sanitiser strips ``<svg>`` tags.

    In the 2×2 layout the horizontal flow within each row is implied by
    reading order.  Only the **diagonal** Proposal → Invoice hand-off is
    drawn explicitly — a clean S-curve from top-right to bottom-left::

        [Research]   [Proposal]
                        ╲
                         ╲  ← this line
                        ╱
        [Invoice]    [Analysis]

    Visibility: the line appears only when Invoice is running (animated
    dash) or both Proposal and Invoice are complete (solid dim line).
    """
    statuses = {
        k: agent_activity.get(k, {}).get("status", "idle")
        for k in ("proposal", "invoice")
    }
    fs, ts = statuses["proposal"], statuses["invoice"]

    # Decide visibility & style
    if ts == "running" and fs in ("running", "complete"):
        line_style = (
            "stroke-dasharray:8 6;"
            "animation:sf-flow-dash 1.5s linear infinite;"
            "opacity:0.85;stroke-width:2.5;"
        )
        glow_opacity = "0.1"
        dot_l = "0.9"
        dot_r = "0.9"
    elif fs == "complete" and ts == "complete":
        line_style = "opacity:0.4;stroke-width:2;stroke-dasharray:none;"
        glow_opacity = "0.06"
        dot_l = "0.6"
        dot_r = "0.6"
    else:
        # Not visible — render an empty iframe at minimal height
        return

    import streamlit.components.v1 as components  # lazy to avoid hot-reload conflicts

    # Single S-curve from top-right (Proposal) to bottom-left (Invoice)
    P = "M 750 8 C 720 30, 280 30, 250 52"

    html = f"""<!DOCTYPE html>
<html><head><style>
html,body{{margin:0;padding:0;background:{C.BG};overflow:hidden;}}
@keyframes sf-flow-dash{{0%{{stroke-dashoffset:30;}}100%{{stroke-dashoffset:0;}}}}
</style></head><body>
<svg viewBox="0 0 1000 60" preserveAspectRatio="none"
     style="width:100%;height:100%;display:block;">
  <defs>
    <linearGradient id="g" x1="100%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{C.PROPOSAL_A}"/>
      <stop offset="100%" stop-color="{C.INVOICE_A}"/>
    </linearGradient>
    <filter id="glow" x="-20%" y="-50%" width="140%" height="200%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <path d="{P}" stroke="{C.PROPOSAL_A}" fill="none" stroke-width="6"
        opacity="{glow_opacity}" filter="url(#glow)"/>
  <path d="{P}" stroke="url(#g)" fill="none" style="{line_style}"/>
  <circle cx="750" cy="8"  r="3.5" fill="{C.PROPOSAL_A}" opacity="{dot_l}"/>
  <circle cx="250" cy="52" r="3.5" fill="{C.INVOICE_A}"  opacity="{dot_r}"/>
</svg>
</body></html>"""

    components.html(html, height=35, scrolling=False)


# ─── Main render function (2×2 grid) ─────────────────────────────


def render_agent_cards(agent_activity: dict, task_outputs: dict | None = None):
    """Render the 4 agent cards in a 2×2 grid with Z-shaped flow lines.

    Layout::

        Row 1:  [Research]   [Proposal]
                     flow lines (Z-shape)
        Row 2:  [Invoice]    [Analysis]

    Sub-tasks and progress are NOT shown here — they are already
    visible in the Activity Feed panel on the right.

    Args:
        agent_activity: Dict keyed by 'research', 'proposal', 'invoice', 'analysis'.
        task_outputs:   Dict with stage keys mapping to output data.
    """
    task_outputs = task_outputs or {}

    # Section header
    st.markdown(
        f"""
        <div style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;
                    color:{C.TEXT_MUTED};font-weight:600;margin:4px 0 8px 0;">
            Agent Activity
        </div>
        """,
        unsafe_allow_html=True,
    )

    agent_keys = ["research", "proposal", "invoice", "analysis"]

    # ── Row 1: Research | Proposal ──
    r1c1, r1c2 = st.columns(2)
    for col, idx in [(r1c1, 0), (r1c2, 1)]:
        agent_def = AGENTS[idx]
        key = agent_keys[idx]
        activity = agent_activity.get(key, {
            "status": "idle", "action": "", "sub_tasks": [], "progress": 0.0,
        })
        with col:
            _render_agent_card(agent_def, activity)
            if activity.get("status") == "complete" and key in task_outputs:
                _render_task_output(key, task_outputs[key])

    # ── Z-shaped flow lines between the two rows ──
    _render_flow_lines(agent_activity)

    # ── Row 2: Invoice | Analysis ──
    r2c1, r2c2 = st.columns(2)
    for col, idx in [(r2c1, 2), (r2c2, 3)]:
        agent_def = AGENTS[idx]
        key = agent_keys[idx]
        activity = agent_activity.get(key, {
            "status": "idle", "action": "", "sub_tasks": [], "progress": 0.0,
        })
        with col:
            _render_agent_card(agent_def, activity)
            if activity.get("status") == "complete" and key in task_outputs:
                _render_task_output(key, task_outputs[key])
