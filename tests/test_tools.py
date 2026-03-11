"""Tests for tool stubs (mock mode)."""

import pytest
import json
import os


class TestComposioTools:
    def test_linkedin_search_mock(self):
        from soloforge.tools.composio_tools import LinkedInSearchTool

        tool = LinkedInSearchTool()
        result = tool._run(query="Jane Smith TechNova")
        data = json.loads(result)
        assert "name" in data
        assert "company" in data
        assert data["source"] == "linkedin_mock"

    def test_gmail_search_mock(self):
        from soloforge.tools.composio_tools import GmailSearchTool

        tool = GmailSearchTool()
        result = tool._run(query="jane@technova.io")
        data = json.loads(result)
        assert "threads" in data
        assert "source" in data
        assert data["source"] == "gmail_mock"

    def test_web_search_mock(self):
        from soloforge.tools.composio_tools import WebSearchTool

        tool = WebSearchTool()
        result = tool._run(query="TechNova funding news")
        data = json.loads(result)
        assert "results" in data
        assert len(data["results"]) > 0
        assert data["source"] == "web_search_mock"

    def test_factory_returns_all_tools(self):
        from soloforge.tools.composio_tools import get_composio_tools

        tools = get_composio_tools()
        assert len(tools) == 3
        names = [t.name for t in tools]
        assert "linkedin_search" in names
        assert "gmail_search" in names
        assert "web_search" in names


class TestProposalStorageTools:
    def test_save_proposal_mock(self):
        from soloforge.tools.proposal_tools import SaveProposalTool

        tool = SaveProposalTool()
        result = tool._run(
            lead_name="Jane Smith",
            company="TechNova Inc.",
            subject="Proposal: TechNova CI/CD",
            body="Full proposal text...",
            price=18000.0,
            scope_summary="CI/CD optimization",
        )
        data = json.loads(result)
        assert "proposal_id" in data
        assert data["status"] == "saved"
        assert data["stored_in"] == "snowflake"
        assert data["source"] == "snowflake_mock"

    def test_save_proposal_returns_correct_fields(self):
        from soloforge.tools.proposal_tools import SaveProposalTool

        tool = SaveProposalTool()
        result = tool._run(
            lead_name="Test Client",
            company="Test Corp",
            subject="Test proposal",
            body="Body text",
            price=5000.0,
        )
        data = json.loads(result)
        assert data["lead_name"] == "Test Client"
        assert data["company"] == "Test Corp"
        assert data["price"] == 5000.0
        assert data["table"] == "SOLOFORGE.PUBLIC.PROPOSALS"


class TestSkyfireInvoiceTools:
    def test_create_invoice_mock(self):
        from soloforge.tools.skyfire_tools import SkyfireCreateInvoiceTool

        tool = SkyfireCreateInvoiceTool()
        result = tool._run(
            client_email="jane@technova.io",
            amount=18000.0,
            description="CI/CD optimization",
            client_name="Jane Smith",
        )
        data = json.loads(result)
        assert "invoice_id" in data
        assert "payment_token_id" in data
        assert data["status"] == "draft"
        assert data["amount"] == 18000.0
        assert data["source"] == "skyfire_mock"
        assert "payment_url" in data

    def test_send_invoice_mock(self):
        from soloforge.tools.skyfire_tools import SkyfireSendInvoiceTool

        tool = SkyfireSendInvoiceTool()
        result = tool._run(invoice_id="sf_inv_mock_test123")
        data = json.loads(result)
        assert data["status"] == "sent"
        assert "sent_at" in data
        assert data["source"] == "skyfire_mock"

    def test_check_status_mock(self):
        from soloforge.tools.skyfire_tools import SkyfireCheckInvoiceStatusTool

        tool = SkyfireCheckInvoiceStatusTool()
        result = tool._run(invoice_id="sf_inv_mock_test123")
        data = json.loads(result)
        assert data["status"] in ("paid", "sent")
        assert data["source"] == "skyfire_mock"


class TestSkyfirePaymentTools:
    def test_check_balance_mock(self):
        from soloforge.tools.skyfire_tools import SkyfireBalanceTool

        tool = SkyfireBalanceTool()
        result = tool._run()
        data = json.loads(result)
        assert "balance" in data
        assert data["environment"] == "sandbox"
        assert data["source"] == "skyfire_mock"

    def test_payment_mock(self):
        from soloforge.tools.skyfire_tools import SkyfirePaymentTool

        tool = SkyfirePaymentTool()
        result = tool._run(
            amount=1.50,
            recipient="Test Vendor",
            purpose="Email verification API",
        )
        data = json.loads(result)
        assert data["status"] == "completed"
        assert data["amount"] == 1.50
        assert "skyfire_payment_id" in data

    def test_payment_budget_exceeded(self):
        from soloforge.tools.skyfire_tools import SkyfirePaymentTool

        tool = SkyfirePaymentTool()
        result = tool._run(
            amount=99999.0,
            recipient="Expensive Vendor",
            purpose="Way over budget",
        )
        data = json.loads(result)
        assert data["status"] == "rejected"
        assert data["error"] == "BUDGET_EXCEEDED"


class TestSnowflakeTools:
    def test_write_mock(self):
        from soloforge.tools.snowflake_tools import SnowflakeWriteTool

        tool = SnowflakeWriteTool()
        result = tool._run(
            table="invoices",
            data=json.dumps({"lead_name": "Test", "amount": 5000}),
        )
        data = json.loads(result)
        assert data["status"] == "inserted"
        assert data["table"] == "invoices"

    def test_read_invoices_mock(self):
        from soloforge.tools.snowflake_tools import SnowflakeReadTool

        tool = SnowflakeReadTool()
        result = tool._run(query="total revenue from all invoices")
        data = json.loads(result)
        assert "total_invoiced" in data or "invoices" in data
        assert data["source"] == "snowflake_mock"

    def test_forecast_mock(self):
        from soloforge.tools.snowflake_tools import SnowflakeForecastTool

        tool = SnowflakeForecastTool()
        result = tool._run(months_ahead=6)
        data = json.loads(result)
        assert "forecast" in data
        assert len(data["forecast"]) == 6
        assert data["source"] == "snowflake_cortex_mock"

        # Verify growth trend
        revenues = [fp["predicted_revenue"] for fp in data["forecast"]]
        assert revenues[-1] > revenues[0], "Forecast should show growth"

        # Verify confidence intervals
        for fp in data["forecast"]:
            assert fp["lower_bound"] < fp["predicted_revenue"] < fp["upper_bound"]
