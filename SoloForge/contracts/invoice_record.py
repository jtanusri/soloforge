"""InvoiceRecord — Output of Invoicer (WS3), input to Revenue Analyst (WS4)."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum


# Strings the LLM may return when it doesn't have a real datetime value.
_UNKNOWN_SENTINELS = frozenset({
    "<unknown>", "unknown", "none", "null", "n/a", "na", "tbd", "",
})


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class InvoiceRecord(BaseModel):
    """Record of a Skyfire invoice with payment tracking."""

    lead_name: str = Field(description="Client name")
    lead_company: str = Field(description="Client company")
    lead_email: str = Field(description="Client email")
    skyfire_invoice_id: Optional[str] = Field(
        default=None, description="Skyfire invoice/token ID"
    )
    amount: float = Field(gt=0, description="Invoice amount in USD")
    currency: str = Field(default="usd", description="Currency code")
    status: InvoiceStatus = Field(default=InvoiceStatus.DRAFT)
    scope_summary: str = Field(default="", description="What the invoice covers")
    human_approved: bool = Field(
        default=False, description="Whether human approved the send"
    )
    skyfire_payment_id: Optional[str] = Field(
        default=None, description="Skyfire payment ID for agent costs (platform fee)"
    )
    skyfire_amount_spent: float = Field(
        default=0.0, description="How much the agent spent via Skyfire"
    )
    payment_url: Optional[str] = Field(
        default=None, description="Skyfire payment link URL for the client"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    sent_at: Optional[datetime] = Field(default=None)
    paid_at: Optional[datetime] = Field(default=None)

    # ------------------------------------------------------------------
    # LLM-safe validators: the LLM sometimes returns placeholder strings
    # like '<UNKNOWN>' for optional datetime fields that have no value.
    # Coerce those to None so Pydantic doesn't raise a ValidationError.
    # ------------------------------------------------------------------
    @field_validator("sent_at", "paid_at", mode="before")
    @classmethod
    def _coerce_unknown_datetimes(cls, v):
        if v is None:
            return None
        if isinstance(v, str) and v.strip().lower() in _UNKNOWN_SENTINELS:
            return None
        return v

    @field_validator("skyfire_invoice_id", "skyfire_payment_id", "payment_url", mode="before")
    @classmethod
    def _coerce_unknown_strings(cls, v):
        if isinstance(v, str) and v.strip().lower() in _UNKNOWN_SENTINELS:
            return None
        return v
