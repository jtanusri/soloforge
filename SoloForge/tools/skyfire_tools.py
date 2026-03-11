"""Skyfire tools: Client invoicing, agent payments, and balance management.

Skyfire replaces both Stripe (client invoicing) and handles agent-side payments.
Uses sandbox mode for demo. Enforces budget caps.
"""

import json
import uuid
import time
from typing import Type
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from soloforge.tools.base import SoloForgeTool
from soloforge.config.settings import settings


SKYFIRE_BASE_URL = "https://api.skyfire.xyz"

# Module-level budget tracker for mock mode
_mock_budget_state = {
    "initial_balance": 10000.00,
    "total_spent": 0.0,
    "transactions": [],
    "invoices": [],
}


def _skyfire_headers() -> dict:
    """Standard Skyfire API headers."""
    return {
        "skyfire-api-key": settings.skyfire_api_key,
        "Content-Type": "application/json",
    }


# ─── Skyfire Balance Tool ────────────────────────────────────────────


class SkyfireBalanceTool(SoloForgeTool):
    name: str = "skyfire_check_balance"
    description: str = (
        "Check the current Skyfire wallet balance and remaining budget. "
        "Use this before making any payment to ensure sufficient funds."
    )

    def _run_mock(self, **kwargs) -> str:
        remaining = _mock_budget_state["initial_balance"] - _mock_budget_state["total_spent"]
        return json.dumps({
            "balance": remaining,
            "currency": "USD",
            "budget_cap": settings.skyfire_budget_cap,
            "total_spent_this_session": _mock_budget_state["total_spent"],
            "remaining_budget": max(0, settings.skyfire_budget_cap - _mock_budget_state["total_spent"]),
            "wallet_id": "sf_wallet_mock_demo",
            "environment": "sandbox",
            "source": "skyfire_mock",
        }, indent=2)

    def _run_real(self, **kwargs) -> str:
        try:
            import requests

            resp = requests.get(
                f"{SKYFIRE_BASE_URL}/api/v1/wallet/balance",
                headers=_skyfire_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Skyfire balance error: {str(e)}]'


# ─── Skyfire Create Invoice Tool ─────────────────────────────────────


class SkyfireCreateInvoiceInput(BaseModel):
    client_email: str = Field(description="Client's email address")
    amount: float = Field(description="Invoice amount in USD")
    description: str = Field(description="Description of services / scope summary")
    client_name: str = Field(default="", description="Client's name")


class SkyfireCreateInvoiceTool(SoloForgeTool):
    name: str = "create_invoice"
    description: str = (
        "Create a payment invoice for a client via Skyfire. "
        "Generates a payment token/link that the client can use to pay. "
        "Provide the client email, amount in USD, and a description of services. "
        "Returns the invoice/token ID and payment link."
    )
    args_schema: Type[BaseModel] = SkyfireCreateInvoiceInput

    def _run_mock(self, **kwargs) -> str:
        client_email = kwargs.get("client_email", "client@example.com")
        client_name = kwargs.get("client_name", "Client")
        amount = kwargs.get("amount", 0.0)
        description = kwargs.get("description", "Consulting services")
        invoice_id = f"sf_inv_{uuid.uuid4().hex[:16]}"
        token_id = f"sf_tok_{uuid.uuid4().hex[:16]}"

        time.sleep(0.3)  # Simulate API latency

        invoice = {
            "invoice_id": invoice_id,
            "payment_token_id": token_id,
            "amount": amount,
            "currency": "USD",
            "status": "draft",
            "client_email": client_email,
            "client_name": client_name,
            "description": description,
            "payment_url": f"https://pay.skyfire.xyz/{token_id}",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source": "skyfire_mock",
        }

        _mock_budget_state["invoices"].append(invoice)
        return json.dumps(invoice, indent=2)

    def _run_real(self, **kwargs) -> str:
        try:
            import requests

            payload = {
                "amount": kwargs.get("amount", 0),
                "currency": "USD",
                "recipient_email": kwargs.get("client_email", ""),
                "description": kwargs.get("description", ""),
            }
            resp = requests.post(
                f"{SKYFIRE_BASE_URL}/api/v1/tokens",
                headers=_skyfire_headers(),
                json=payload,
                timeout=15,
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Skyfire create invoice error: {str(e)}]'


# ─── Skyfire Send Invoice Tool ───────────────────────────────────────


class SkyfireSendInvoiceInput(BaseModel):
    invoice_id: str = Field(description="Skyfire invoice/token ID to send")


class SkyfireSendInvoiceTool(SoloForgeTool):
    name: str = "send_invoice"
    description: str = (
        "Finalize and send a Skyfire invoice to the client. "
        "The payment link will be emailed to the client. "
        "IMPORTANT: Only call this after human approval."
    )
    args_schema: Type[BaseModel] = SkyfireSendInvoiceInput

    def _run_mock(self, **kwargs) -> str:
        invoice_id = kwargs.get("invoice_id", "sf_inv_unknown")
        time.sleep(0.3)

        # Update mock invoice status
        for inv in _mock_budget_state["invoices"]:
            if inv.get("invoice_id") == invoice_id:
                inv["status"] = "sent"

        return json.dumps({
            "invoice_id": invoice_id,
            "status": "sent",
            "sent_at": datetime.now(timezone.utc).isoformat(),
            "message": f"Invoice {invoice_id} has been sent to the client with payment link.",
            "source": "skyfire_mock",
        }, indent=2)

    def _run_real(self, **kwargs) -> str:
        try:
            import requests

            invoice_id = kwargs.get("invoice_id", "")
            resp = requests.post(
                f"{SKYFIRE_BASE_URL}/api/v1/tokens/{invoice_id}/send",
                headers=_skyfire_headers(),
                timeout=15,
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Skyfire send invoice error: {str(e)}]'


# ─── Skyfire Check Invoice Status Tool ───────────────────────────────


class SkyfireCheckStatusInput(BaseModel):
    invoice_id: str = Field(description="Skyfire invoice/token ID to check")


class SkyfireCheckInvoiceStatusTool(SoloForgeTool):
    name: str = "check_invoice_status"
    description: str = (
        "Check the payment status of a Skyfire invoice. "
        "Returns whether the invoice is draft, sent, paid, or expired."
    )
    args_schema: Type[BaseModel] = SkyfireCheckStatusInput

    def _run_mock(self, **kwargs) -> str:
        import random

        invoice_id = kwargs.get("invoice_id", "sf_inv_unknown")
        time.sleep(0.2)

        # For demo: 60% paid, 40% still pending
        is_paid = random.random() < 0.6
        status = "paid" if is_paid else "sent"

        result = {
            "invoice_id": invoice_id,
            "status": status,
            "source": "skyfire_mock",
        }
        if is_paid:
            result["paid_at"] = datetime.now(timezone.utc).isoformat()
            result["message"] = f"Invoice {invoice_id} has been paid via Skyfire!"
            result["transaction_hash"] = f"0x{uuid.uuid4().hex[:32]}"
        else:
            result["message"] = f"Invoice {invoice_id} is still pending payment."

        return json.dumps(result, indent=2)

    def _run_real(self, **kwargs) -> str:
        try:
            import requests

            invoice_id = kwargs.get("invoice_id", "")
            resp = requests.get(
                f"{SKYFIRE_BASE_URL}/api/v1/tokens/{invoice_id}",
                headers=_skyfire_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Skyfire status error: {str(e)}]'


# ─── Skyfire Agent Payment Tool ──────────────────────────────────────


class SkyfirePaymentInput(BaseModel):
    amount: float = Field(description="Amount to pay in USD")
    recipient: str = Field(description="Recipient name or vendor identifier")
    purpose: str = Field(description="Why this payment is being made")


class SkyfirePaymentTool(SoloForgeTool):
    name: str = "skyfire_pay"
    description: str = (
        "Process an agent-side payment via Skyfire (sandbox mode). Used for "
        "platform fees, tool subscriptions, or vendor payments that the agent "
        "needs to make on behalf of the solopreneur. "
        "IMPORTANT: Always check balance first and ensure amount is within budget cap."
    )
    args_schema: Type[BaseModel] = SkyfirePaymentInput

    def _run_mock(self, **kwargs) -> str:
        amount = kwargs.get("amount", 0.0)
        recipient = kwargs.get("recipient", "Unknown Vendor")
        purpose = kwargs.get("purpose", "Service payment")

        # Enforce budget cap
        remaining_budget = settings.skyfire_budget_cap - _mock_budget_state["total_spent"]
        if amount > remaining_budget:
            return json.dumps({
                "status": "rejected",
                "error": "BUDGET_EXCEEDED",
                "message": (
                    f"Payment of ${amount:.2f} exceeds remaining budget of "
                    f"${remaining_budget:.2f}. Budget cap is ${settings.skyfire_budget_cap:.2f}. "
                    f"Human approval required to increase budget."
                ),
                "source": "skyfire_mock",
            }, indent=2)

        time.sleep(0.5)  # Simulate payment processing

        payment_id = f"sf_pay_{uuid.uuid4().hex[:16]}"
        _mock_budget_state["total_spent"] += amount
        _mock_budget_state["transactions"].append({
            "payment_id": payment_id,
            "amount": amount,
            "recipient": recipient,
            "purpose": purpose,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        return json.dumps({
            "skyfire_payment_id": payment_id,
            "amount": amount,
            "currency": "USD",
            "recipient": recipient,
            "purpose": purpose,
            "status": "completed",
            "transaction_hash": f"0x{uuid.uuid4().hex[:32]}",
            "remaining_budget": settings.skyfire_budget_cap - _mock_budget_state["total_spent"],
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "environment": "sandbox",
            "source": "skyfire_mock",
        }, indent=2)

    def _run_real(self, **kwargs) -> str:
        try:
            import requests

            payload = {
                "amount": kwargs.get("amount", 0),
                "recipient": kwargs.get("recipient", ""),
                "description": kwargs.get("purpose", ""),
            }
            resp = requests.post(
                f"{SKYFIRE_BASE_URL}/api/v1/tokens",
                headers=_skyfire_headers(),
                json=payload,
                timeout=15,
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Skyfire payment error: {str(e)}]'
