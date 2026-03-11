"""KPI Cards — Progressive revenue metrics with gradient accents.

Gradient Agentic theme: dark cards with gradient text highlights.
"""

from __future__ import annotations

import streamlit as st
from soloforge.contracts.revenue_snapshot import RevenueSnapshot
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS


def _kpi_card(label: str, value: str, delta: str = "", delta_up: bool = True,
              gradient: str | None = None) -> str:
    """Return HTML for a single KPI card."""
    grad = gradient or AGENT_GRADIENTS["analysis"]["gradient"]

    # Delta colour
    if delta:
        d_color = C.KPI_GREEN if delta_up else C.KPI_RED
        delta_html = f'<div style="font-size:0.75rem;color:{d_color};margin-top:4px;">{delta}</div>'
    else:
        delta_html = ""

    return f"""
    <div style="
        background: {C.SURFACE};
        border: 1px solid {C.BORDER};
        border-radius: 12px;
        padding: 20px 16px;
        text-align: center;
        min-height: 120px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    ">
        <div style="font-size:0.65rem;text-transform:uppercase;letter-spacing:0.1em;
                    color:{C.TEXT_MUTED};font-weight:600;">{label}</div>
        <div style="font-size:1.7rem;font-weight:700;letter-spacing:-0.02em;margin:6px 0 0 0;
                    background:{grad};-webkit-background-clip:text;
                    -webkit-text-fill-color:transparent;background-clip:text;">
            {value}
        </div>
        {delta_html}
    </div>
    """


def _render_full_kpis(data: dict):
    """Render KPIs from a complete RevenueSnapshot."""
    total = data.get("total_revenue", 0)
    outstanding = data.get("outstanding_invoices", 0)
    out_count = data.get("outstanding_count", 0)
    mrr = data.get("monthly_recurring", 0)
    close_rate = data.get("close_rate", 0)

    # Compute delta from forecast
    forecast = data.get("forecast", [])
    delta_text = ""
    delta_up = True
    if forecast:
        first = forecast[0] if isinstance(forecast[0], dict) else {}
        predicted = first.get("predicted_revenue", 0)
        if predicted > 0:
            pct = ((total - predicted) / predicted) * 100
            delta_text = f"{'▲' if pct >= 0 else '▼'} {abs(pct):.0f}% vs forecast"
            delta_up = pct >= 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            _kpi_card("Total Revenue", f"${total:,.0f}", delta_text, delta_up,
                      AGENT_GRADIENTS["proposal"]["gradient"]),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            _kpi_card("Outstanding", f"${outstanding:,.0f}",
                      f"{out_count} invoice{'s' if out_count != 1 else ''}",
                      False,
                      AGENT_GRADIENTS["invoice"]["gradient"]),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            _kpi_card("Monthly Recurring", f"${mrr:,.0f}", "", True,
                      AGENT_GRADIENTS["research"]["gradient"]),
            unsafe_allow_html=True,
        )
    with c4:
        above = close_rate > 0.3
        st.markdown(
            _kpi_card("Close Rate", f"{close_rate * 100:.0f}%",
                      "▲ Above avg" if above else "▼ Below avg",
                      above,
                      AGENT_GRADIENTS["analysis"]["gradient"]),
            unsafe_allow_html=True,
        )


def render_kpis(
    snapshot: RevenueSnapshot | dict | None = None,
    task_outputs: dict | None = None,
):
    """Render 4 KPI metric cards that update progressively as stages complete.

    Args:
        snapshot:     Final RevenueSnapshot (available after analysis completes)
        task_outputs: Per-stage output dict — keys: research, proposal, invoice, analysis
    """
    task_outputs = task_outputs or {}

    # Section header
    st.markdown(
        f"""
        <div style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;
                    color:{C.TEXT_MUTED};font-weight:600;margin:8px 0 10px 0;">
            Key Metrics
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Full snapshot available → show real data
    if snapshot is not None:
        data = snapshot.model_dump() if hasattr(snapshot, "model_dump") else snapshot
        if isinstance(data, dict) and "total_revenue" in data:
            _render_full_kpis(data)
            return

    # ── Progressive KPIs from partial task outputs
    proposal_data = task_outputs.get("proposal")
    invoice_data = task_outputs.get("invoice")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            _kpi_card("Total Revenue", "$0", "Awaiting pipeline", True,
                      AGENT_GRADIENTS["proposal"]["gradient"]),
            unsafe_allow_html=True,
        )
    with c2:
        if isinstance(proposal_data, dict):
            price = proposal_data.get("price", 0)
            st.markdown(
                _kpi_card("Deal Pipeline", f"${price:,.0f}", "1 proposal", True,
                          AGENT_GRADIENTS["invoice"]["gradient"]),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                _kpi_card("Deal Pipeline", "$0", "No proposals yet", True,
                          AGENT_GRADIENTS["invoice"]["gradient"]),
                unsafe_allow_html=True,
            )
    with c3:
        if isinstance(invoice_data, dict):
            amount = invoice_data.get("amount", 0)
            inv_status = invoice_data.get("status", "draft")
            st.markdown(
                _kpi_card("Invoice", f"${amount:,.0f}", f"Status: {inv_status}", True,
                          AGENT_GRADIENTS["research"]["gradient"]),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                _kpi_card("Invoice", "$0", "No invoices yet", True,
                          AGENT_GRADIENTS["research"]["gradient"]),
                unsafe_allow_html=True,
            )
    with c4:
        st.markdown(
            _kpi_card("Close Rate", "--%", "Awaiting analysis", True,
                      AGENT_GRADIENTS["analysis"]["gradient"]),
            unsafe_allow_html=True,
        )
