"""Shared test fixtures for SoloForge tests."""

import os
import pytest
from datetime import datetime


@pytest.fixture(autouse=True)
def force_mock_mode():
    """Ensure all tests use mock tools."""
    os.environ["USE_MOCK_TOOLS"] = "true"
    os.environ["ANTHROPIC_API_KEY"] = os.environ.get("ANTHROPIC_API_KEY", "sk-ant-test-key")
    yield


@pytest.fixture
def sample_lead_dossier():
    """A realistic LeadDossier fixture."""
    from soloforge.contracts.lead_dossier import LeadDossier

    return LeadDossier(
        name="Jane Smith",
        company="TechNova Inc.",
        role="VP of Engineering",
        email="jane.smith@technova.io",
        linkedin_url="https://linkedin.com/in/janesmith",
        industry="B2B SaaS",
        company_size="200-500 employees",
        pain_points=[
            "Struggling with developer productivity tooling",
            "High infrastructure costs on AWS",
            "Need for better CI/CD pipeline automation",
        ],
        recent_activity=[
            "Posted about scaling challenges on LinkedIn",
            "Company raised Series B ($25M) last month",
            "Hiring 50 new engineers",
        ],
        budget_signals="Recent $25M fundraise suggests budget for tooling investments",
        competitor_tools=["GitHub Actions", "Datadog", "PagerDuty"],
        data_sources=["linkedin", "web_search", "gmail"],
        confidence_score=0.85,
        raw_input="Jane Smith, VP of Engineering at TechNova Inc. - jane.smith@technova.io",
        researched_at=datetime(2025, 12, 15, 10, 30, 0),
    )


@pytest.fixture
def sample_proposal():
    """A realistic Proposal fixture."""
    from soloforge.contracts.proposal import Proposal

    return Proposal(
        lead_name="Jane Smith",
        lead_company="TechNova Inc.",
        lead_email="jane.smith@technova.io",
        subject="Cut your CI/CD costs by 40% — custom proposal for TechNova",
        body=(
            "Hi Jane,\n\n"
            "I saw TechNova's recent Series B announcement — congrats! "
            "With 50 new engineers coming on board, your CI/CD pipeline costs "
            "are about to skyrocket...\n\n"
            "We specialize in exactly this kind of optimization. For companies "
            "like TechNova, we typically achieve 40-60% cost reduction while "
            "cutting build times in half...\n\n"
            "**Proposed engagement:**\n"
            "- Pipeline audit and optimization roadmap\n"
            "- Migration implementation\n"
            "- Team training and handoff\n\n"
            "Investment: $18,000 over 6 weeks\n\n"
            "Would a 15-minute call next week work to discuss?\n\n"
            "Best,\nSoloForge"
        ),
        price=18000.0,
        scope_summary="CI/CD pipeline audit, optimization, and migration for TechNova's engineering team",
        deliverables=[
            "Pipeline audit report",
            "Optimization roadmap",
            "Migration implementation",
            "Team training sessions",
        ],
        timeline_weeks=6,
        proposal_id="prop_mock_abc123",
        email_sent=False,
    )


@pytest.fixture
def sample_invoice_record():
    """A realistic InvoiceRecord fixture."""
    from soloforge.contracts.invoice_record import InvoiceRecord, InvoiceStatus

    return InvoiceRecord(
        lead_name="Jane Smith",
        lead_company="TechNova Inc.",
        lead_email="jane.smith@technova.io",
        skyfire_invoice_id="sf_inv_mock_test123",
        amount=18000.0,
        currency="usd",
        status=InvoiceStatus.SENT,
        scope_summary="CI/CD pipeline optimization",
        human_approved=True,
        skyfire_payment_id="sf_pay_test456",
        skyfire_amount_spent=1800.0,
        payment_url="https://pay.skyfire.xyz/sf_tok_mock_test123",
        sent_at=datetime(2025, 12, 15, 11, 0, 0),
    )


@pytest.fixture
def sample_revenue_snapshot():
    """A realistic RevenueSnapshot fixture."""
    from soloforge.contracts.revenue_snapshot import (
        RevenueSnapshot,
        ForecastPoint,
        UpsellOpportunity,
    )

    return RevenueSnapshot(
        total_revenue=99000.0,
        outstanding_invoices=21500.0,
        outstanding_count=2,
        monthly_recurring=16500.0,
        avg_deal_size=17285.0,
        close_rate=0.71,
        forecast=[
            ForecastPoint(month="2026-01", predicted_revenue=17280.0, lower_bound=15552.0, upper_bound=19008.0),
            ForecastPoint(month="2026-02", predicted_revenue=18662.0, lower_bound=16796.0, upper_bound=20528.0),
            ForecastPoint(month="2026-03", predicted_revenue=20155.0, lower_bound=18140.0, upper_bound=22171.0),
        ],
        upsell_opportunities=[
            UpsellOpportunity(
                client_name="Marcus Rodriguez",
                company="CloudScale AI",
                current_contract_value=24000.0,
                suggested_upsell="ML pipeline optimization",
                estimated_additional_revenue=15000.0,
                confidence=0.75,
                reasoning="Last contact 72 days ago. Project completed successfully.",
            ),
        ],
        insights=[
            "Revenue growing 8% MoM",
            "2 outstanding invoices totaling $21,500",
        ],
    )
