"""Proposal — Output of Proposal Writer (WS2), input to Invoicer (WS3)."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


# Strings the LLM may return when it doesn't have a real value.
_UNKNOWN_SENTINELS = frozenset({
    "<unknown>", "unknown", "none", "null", "n/a", "na", "tbd", "",
})


class Proposal(BaseModel):
    """A personalized client proposal with pricing and deliverables."""

    lead_name: str = Field(description="Lead's full name (from dossier)")
    lead_company: str = Field(description="Lead's company (from dossier)")
    lead_email: str = Field(description="Lead's email (from dossier)")
    subject: str = Field(description="Email subject line")
    body: str = Field(description="Full proposal email body (markdown)")
    price: float = Field(gt=0, description="Proposed project price in USD")
    scope_summary: str = Field(description="One-paragraph scope of work")
    deliverables: list[str] = Field(description="List of deliverables")
    timeline_weeks: int = Field(gt=0, description="Estimated timeline in weeks")
    proposal_id: Optional[str] = Field(
        default=None, description="Proposal ID from Snowflake storage"
    )
    email_sent: bool = Field(
        default=False, description="Whether the proposal email was sent"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # ------------------------------------------------------------------
    # LLM-safe validators: coerce placeholder strings to None / defaults
    # ------------------------------------------------------------------
    @field_validator("proposal_id", mode="before")
    @classmethod
    def _coerce_unknown_strings(cls, v):
        if isinstance(v, str) and v.strip().lower() in _UNKNOWN_SENTINELS:
            return None
        return v

    @field_validator("created_at", mode="before")
    @classmethod
    def _coerce_unknown_datetime(cls, v):
        if isinstance(v, str) and v.strip().lower() in _UNKNOWN_SENTINELS:
            return datetime.utcnow()
        return v
