"""Tests for Pydantic data contracts."""

import pytest
import json
from datetime import datetime


class TestLeadDossier:
    def test_valid_dossier(self, sample_lead_dossier):
        assert sample_lead_dossier.name == "Jane Smith"
        assert sample_lead_dossier.company == "TechNova Inc."
        assert sample_lead_dossier.confidence_score == 0.85
        assert len(sample_lead_dossier.pain_points) >= 2

    def test_confidence_bounds(self):
        from soloforge.contracts.lead_dossier import LeadDossier

        with pytest.raises(Exception):
            LeadDossier(
                name="Test",
                company="Test Co",
                role="CEO",
                email="test@test.com",
                industry="Tech",
                pain_points=["pain"],
                recent_activity=["activity"],
                confidence_score=1.5,  # Over 1.0 — should fail
            )

    def test_serialization(self, sample_lead_dossier):
        json_str = sample_lead_dossier.model_dump_json()
        data = json.loads(json_str)
        assert data["name"] == "Jane Smith"
        assert isinstance(data["pain_points"], list)

    def test_optional_fields(self):
        from soloforge.contracts.lead_dossier import LeadDossier

        dossier = LeadDossier(
            name="Test Person",
            company="Test Corp",
            role="Engineer",
            email="test@example.com",
            industry="Technology",
            pain_points=["Problem 1"],
            recent_activity=["News 1"],
            confidence_score=0.5,
        )
        assert dossier.linkedin_url is None
        assert dossier.company_size is None
        assert dossier.budget_signals is None
        assert dossier.data_sources == []


class TestProposal:
    def test_valid_proposal(self, sample_proposal):
        assert sample_proposal.price == 18000.0
        assert sample_proposal.timeline_weeks == 6
        assert sample_proposal.email_sent is False
        assert len(sample_proposal.deliverables) == 4

    def test_price_must_be_positive(self):
        from soloforge.contracts.proposal import Proposal

        with pytest.raises(Exception):
            Proposal(
                lead_name="Test",
                lead_company="Test",
                lead_email="test@test.com",
                subject="Test",
                body="Test body",
                price=-100,  # Negative — should fail
                scope_summary="Test scope",
                deliverables=["Item 1"],
                timeline_weeks=4,
            )

    def test_serialization(self, sample_proposal):
        data = sample_proposal.model_dump()
        assert data["lead_name"] == "Jane Smith"
        assert data["price"] == 18000.0


class TestInvoiceRecord:
    def test_valid_invoice(self, sample_invoice_record):
        assert sample_invoice_record.amount == 18000.0
        assert sample_invoice_record.status.value == "sent"
        assert sample_invoice_record.human_approved is True

    def test_status_enum(self):
        from soloforge.contracts.invoice_record import InvoiceStatus

        assert InvoiceStatus.DRAFT == "draft"
        assert InvoiceStatus.PAID == "paid"
        assert InvoiceStatus.OVERDUE == "overdue"

    def test_defaults(self):
        from soloforge.contracts.invoice_record import InvoiceRecord

        invoice = InvoiceRecord(
            lead_name="Test",
            lead_company="Test Co",
            lead_email="test@test.com",
            amount=5000.0,
        )
        assert invoice.status.value == "draft"
        assert invoice.human_approved is False
        assert invoice.skyfire_amount_spent == 0.0
        assert invoice.skyfire_invoice_id is None


class TestRevenueSnapshot:
    def test_valid_snapshot(self, sample_revenue_snapshot):
        assert sample_revenue_snapshot.total_revenue == 99000.0
        assert len(sample_revenue_snapshot.forecast) == 3
        assert len(sample_revenue_snapshot.upsell_opportunities) == 1
        assert sample_revenue_snapshot.close_rate == 0.71

    def test_forecast_points(self, sample_revenue_snapshot):
        fp = sample_revenue_snapshot.forecast[0]
        assert fp.month == "2026-01"
        assert fp.lower_bound < fp.predicted_revenue < fp.upper_bound

    def test_upsell_opportunity(self, sample_revenue_snapshot):
        opp = sample_revenue_snapshot.upsell_opportunities[0]
        assert opp.client_name == "Marcus Rodriguez"
        assert 0 <= opp.confidence <= 1

    def test_serialization_roundtrip(self, sample_revenue_snapshot):
        json_str = sample_revenue_snapshot.model_dump_json()
        from soloforge.contracts.revenue_snapshot import RevenueSnapshot
        rebuilt = RevenueSnapshot.model_validate_json(json_str)
        assert rebuilt.total_revenue == sample_revenue_snapshot.total_revenue
        assert len(rebuilt.forecast) == len(sample_revenue_snapshot.forecast)
