"""Approval Modal — Human-in-the-loop gate for invoices (Gradient Agentic theme)."""

from __future__ import annotations

import streamlit as st
from soloforge.dashboard.components.theme import C, AGENT_GRADIENTS


def render_approval_modal(pending_invoice: dict | None = None):
    """Render the human approval modal for invoice sending.

    Args:
        pending_invoice: Dict with invoice details to display
    """
    if not pending_invoice:
        return

    inv_grad = AGENT_GRADIENTS["invoice"]["gradient"]

    st.markdown(
        f"""
        <div style="
            background: {C.SURFACE};
            border: 1px solid {C.WARNING};
            border-radius: 12px;
            padding: 24px;
            margin: 16px 0;
        ">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:16px;">
                <span style="font-size:1.5rem;">⚠️</span>
                <div>
                    <div style="color:{C.WARNING};font-weight:700;font-size:1rem;">
                        Human Approval Required
                    </div>
                    <div style="color:{C.TEXT_MUTED};font-size:0.8rem;">
                        Review the invoice details below before sending
                    </div>
                </div>
            </div>
            <table style="width:100%;border-collapse:collapse;">
                <tr>
                    <td style="padding:8px 0;color:{C.TEXT_MUTED};width:140px;
                               font-size:0.85rem;">Client</td>
                    <td style="padding:8px 0;font-weight:600;color:{C.TEXT};">
                        {pending_invoice.get('lead_name', 'N/A')}
                    </td>
                </tr>
                <tr>
                    <td style="padding:8px 0;color:{C.TEXT_MUTED};font-size:0.85rem;">Company</td>
                    <td style="padding:8px 0;font-weight:600;color:{C.TEXT};">
                        {pending_invoice.get('lead_company', 'N/A')}
                    </td>
                </tr>
                <tr>
                    <td style="padding:8px 0;color:{C.TEXT_MUTED};font-size:0.85rem;">Email</td>
                    <td style="padding:8px 0;color:{C.TEXT};">
                        {pending_invoice.get('lead_email', 'N/A')}
                    </td>
                </tr>
                <tr>
                    <td style="padding:8px 0;color:{C.TEXT_MUTED};font-size:0.85rem;">Amount</td>
                    <td style="padding:8px 0;font-size:1.4em;font-weight:700;">
                        <span style="background:{inv_grad};-webkit-background-clip:text;
                                     -webkit-text-fill-color:transparent;background-clip:text;">
                            ${pending_invoice.get('amount', 0):,.2f}
                        </span>
                    </td>
                </tr>
                <tr>
                    <td style="padding:8px 0;color:{C.TEXT_MUTED};font-size:0.85rem;">Scope</td>
                    <td style="padding:8px 0;color:{C.TEXT};">
                        {pending_invoice.get('scope_summary', 'N/A')}
                    </td>
                </tr>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "✅ Approve & Send",
            type="primary",
            use_container_width=True,
            key="approve_invoice",
        ):
            st.session_state.approval_result = "approved"
            st.session_state.approval_pending = False
            st.success("Invoice approved! Sending...")
            st.rerun()

    with col2:
        if st.button(
            "❌ Reject",
            type="secondary",
            use_container_width=True,
            key="reject_invoice",
        ):
            st.session_state.show_rejection_feedback = True

    # Rejection feedback
    if st.session_state.get("show_rejection_feedback", False):
        feedback = st.text_area(
            "Rejection feedback (optional)",
            placeholder="e.g., 'Price too high, reduce by 20%' or 'Wrong client email'",
            key="rejection_feedback",
        )
        if st.button("Submit Rejection", key="submit_rejection"):
            st.session_state.approval_result = f"rejected:{feedback}"
            st.session_state.approval_pending = False
            st.session_state.show_rejection_feedback = False
            st.info("Invoice rejected. Agent will revise...")
            st.rerun()
