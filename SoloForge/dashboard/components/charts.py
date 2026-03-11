"""Charts — Revenue forecast, upsell table, insights (Gradient Agentic dark theme).

All data is dynamic — sourced from the RevenueSnapshot produced by the
Revenue Analyst agent.  Before the pipeline runs, placeholders are shown.
"""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go
from soloforge.contracts.revenue_snapshot import RevenueSnapshot
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS


# ── Plotly dark layout shared across charts ─────────────────────────

_DARK_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#16161D",
    font=dict(family="Inter, sans-serif", color="#9CA3AF", size=11),
    margin=dict(l=0, r=0, t=10, b=0),
    xaxis=dict(gridcolor="#2A2A3A", zeroline=False),
    yaxis=dict(gridcolor="#2A2A3A", zeroline=False),
    legend=dict(
        orientation="h",
        yanchor="bottom", y=1.02,
        xanchor="right", x=1,
        font=dict(color="#9CA3AF"),
    ),
)


def _extract_snapshot_data(snapshot: RevenueSnapshot | dict | None) -> dict | None:
    """Normalise snapshot to a plain dict, or return None."""
    if snapshot is None:
        return None
    if isinstance(snapshot, dict):
        if "total_revenue" not in snapshot and "forecast" not in snapshot:
            return None
        return snapshot
    return snapshot.model_dump()


def _section_header(text: str):
    """Small uppercase section header matching theme."""
    st.markdown(
        f"""
        <div style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;
                    color:{C.TEXT_MUTED};font-weight:600;margin:8px 0 10px 0;">
            {text}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Forecast Chart ──────────────────────────────────────────────────


def render_forecast_chart(
    snapshot: RevenueSnapshot | dict | None = None,
    task_outputs: dict | None = None,
):
    """Render the revenue forecast line chart with confidence band (dark theme).

    Args:
        snapshot:     Final RevenueSnapshot (crew_result)
        task_outputs: Per-stage outputs — analysis stage contains forecast data
    """
    _section_header("Revenue Forecast")
    task_outputs = task_outputs or {}

    data = _extract_snapshot_data(snapshot)
    if data is None:
        analysis_out = task_outputs.get("analysis")
        if isinstance(analysis_out, dict):
            data = analysis_out

    if data is None:
        st.markdown(
            f"""
            <div style="background:{C.SURFACE};border:1px solid {C.BORDER};
                        border-radius:12px;padding:32px;text-align:center;">
                <div style="font-size:1.5rem;margin-bottom:8px;">📈</div>
                <div style="color:{C.TEXT_MUTED};font-size:0.85rem;">
                    No forecast data yet — run the pipeline to generate predictions
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    forecast_data = data.get("forecast", [])
    if not forecast_data:
        st.info("The Revenue Analyst did not produce forecast points.")
        return

    months = [fp["month"] for fp in forecast_data]
    predicted = [fp["predicted_revenue"] for fp in forecast_data]
    lower = [fp["lower_bound"] for fp in forecast_data]
    upper = [fp["upper_bound"] for fp in forecast_data]

    try:
        fig = go.Figure()

        # Confidence band — gradient fill
        fig.add_trace(go.Scatter(
            x=months + months[::-1],
            y=upper + lower[::-1],
            fill="toself",
            fillcolor="rgba(139, 92, 246, 0.12)",
            line=dict(color="rgba(0,0,0,0)"),
            name="90% Confidence",
            showlegend=True,
        ))

        # Forecast line — gradient-like two-tone
        fig.add_trace(go.Scatter(
            x=months,
            y=predicted,
            mode="lines+markers",
            name="Forecast",
            line=dict(color="#8B5CF6", width=3),
            marker=dict(size=8, symbol="diamond", color="#EC4899",
                        line=dict(width=2, color="#8B5CF6")),
        ))

        fig.update_layout(
            **_DARK_LAYOUT,
            height=350,
            xaxis_title="Month",
            yaxis_title="Revenue (USD)",
            yaxis_tickprefix="$",
            yaxis_tickformat=",",
        )

        st.plotly_chart(fig, use_container_width=True)

    except (AttributeError, ImportError):
        # Transient numpy circular-import during Streamlit hot-reload — show
        # a graceful placeholder; next auto-refresh will render the chart.
        st.markdown(
            f"""
            <div style="background:{C.SURFACE};border:1px solid {C.BORDER};
                        border-radius:12px;padding:32px;text-align:center;">
                <div style="font-size:1.5rem;margin-bottom:8px;">📈</div>
                <div style="color:{C.TEXT_MUTED};font-size:0.85rem;">
                    Loading chart… refreshing shortly
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ── Upsell Table ────────────────────────────────────────────────────


def render_upsell_table(
    snapshot: RevenueSnapshot | dict | None = None,
    task_outputs: dict | None = None,
):
    """Render the upsell opportunities as dark themed cards."""
    _section_header("Upsell Opportunities")
    task_outputs = task_outputs or {}

    data = _extract_snapshot_data(snapshot)
    if data is None:
        analysis_out = task_outputs.get("analysis")
        if isinstance(analysis_out, dict):
            data = analysis_out

    if data is None:
        st.markdown(
            f"""
            <div style="background:{C.SURFACE};border:1px solid {C.BORDER};
                        border-radius:12px;padding:32px;text-align:center;">
                <div style="font-size:1.5rem;margin-bottom:8px;">🎯</div>
                <div style="color:{C.TEXT_MUTED};font-size:0.85rem;">
                    No upsell data yet — run the pipeline to identify opportunities
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    upsells = data.get("upsell_opportunities", [])
    if not upsells:
        st.info("No upsell opportunities identified in this run.")
        return

    for opp in upsells:
        confidence = opp.get("confidence", 0)
        if confidence > 0.7:
            conf_color = C.SUCCESS
        elif confidence > 0.4:
            conf_color = C.WARNING
        else:
            conf_color = C.DANGER

        # Gradient left border based on confidence
        grad = AGENT_GRADIENTS["analysis"]["gradient"]

        st.markdown(
            f"""
            <div style="
                position: relative;
                background: {C.SURFACE};
                border: 1px solid {C.BORDER};
                border-left: 3px solid {conf_color};
                border-radius: 0 10px 10px 0;
                padding: 14px 16px;
                margin: 8px 0;
            ">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <strong style="color:{C.TEXT};">{opp.get('client_name', 'Unknown')}</strong>
                        <span style="color:{C.TEXT_MUTED};font-size:0.85rem;">
                            at {opp.get('company', 'Unknown')}
                        </span>
                    </div>
                    <div style="
                        background: {conf_color}20;
                        color: {conf_color};
                        padding: 2px 10px;
                        border-radius: 12px;
                        font-size: 0.7rem;
                        font-weight: 600;
                    ">
                        {confidence * 100:.0f}%
                    </div>
                </div>
                <div style="color:{C.TEXT_MUTED};margin-top:6px;font-size:0.85rem;">
                    {opp.get('suggested_upsell', 'N/A')}
                </div>
                <div style="color:{C.SUCCESS};font-weight:600;margin-top:6px;font-size:0.9rem;">
                    +${opp.get('estimated_additional_revenue', 0):,.0f} potential
                </div>
                <div style="color:{C.TEXT_DIM};font-size:0.75rem;margin-top:4px;">
                    {opp.get('reasoning', '')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ── Insights ────────────────────────────────────────────────────────


def render_insights(
    snapshot: RevenueSnapshot | dict | None = None,
    task_outputs: dict | None = None,
):
    """Render key insights from the Revenue Analyst."""
    task_outputs = task_outputs or {}

    data = _extract_snapshot_data(snapshot)
    if data is None:
        analysis_out = task_outputs.get("analysis")
        if isinstance(analysis_out, dict):
            data = analysis_out

    if data is None:
        _section_header("Key Insights")
        st.markdown(
            f"""
            <div style="background:{C.SURFACE};border:1px solid {C.BORDER};
                        border-radius:12px;padding:32px;text-align:center;">
                <div style="font-size:1.5rem;margin-bottom:8px;">💡</div>
                <div style="color:{C.TEXT_MUTED};font-size:0.85rem;">
                    No insights yet — run the pipeline to generate analysis
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    insights = data.get("insights", [])
    if insights:
        _section_header("Key Insights")

        insights_html = ""
        for insight in insights:
            insights_html += f"""
            <div style="padding:8px 12px;border-left:3px solid {C.ANALYSIS_A};
                        margin:6px 0;color:{C.TEXT};font-size:0.85rem;
                        background:{C.SURFACE};border-radius:0 8px 8px 0;">
                {insight}
            </div>
            """

        st.markdown(
            f"""
            <div style="background:{C.BG};border:1px solid {C.BORDER};
                        border-radius:12px;padding:12px;">
                {insights_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
