"""LeadDossier — Output of Lead Researcher (WS1), input to Proposal Writer (WS2)."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


# Strings the LLM may return when it doesn't have a real value.
_UNKNOWN_SENTINELS = frozenset({
    "<unknown>", "unknown", "none", "null", "n/a", "na", "tbd", "",
})


class LeadDossier(BaseModel):
    """Comprehensive research dossier on a potential client lead."""

    name: str = Field(description="Full name of the lead")
    company: str = Field(description="Company name")
    role: str = Field(description="Job title / role")
    email: str = Field(description="Primary email address")
    linkedin_url: Optional[str] = Field(
        default=None, description="LinkedIn profile URL"
    )
    industry: str = Field(description="Industry vertical")
    company_size: Optional[str] = Field(
        default=None, description="e.g., '50-200 employees'"
    )
    pain_points: list[str] = Field(
        description="Identified pain points or needs (at least 2-3)"
    )
    recent_activity: list[str] = Field(
        description="Recent posts, job changes, company news, or funding"
    )
    budget_signals: Optional[str] = Field(
        default=None, description="Signals of budget availability or buying intent"
    )
    competitor_tools: list[str] = Field(
        default_factory=list,
        description="Tools or vendors they currently use",
    )
    data_sources: list[str] = Field(
        default_factory=list,
        description="Sources used: linkedin, web_search, gmail, apollo",
    )
    confidence_score: float = Field(
        ge=0.0, le=1.0, description="Overall research confidence 0-1"
    )
    raw_input: str = Field(
        default="", description="The original user input that triggered research"
    )
    researched_at: datetime = Field(default_factory=datetime.utcnow)

    # ------------------------------------------------------------------
    # LLM-safe validators: coerce placeholder strings to None
    # ------------------------------------------------------------------
    @field_validator("linkedin_url", "company_size", "budget_signals", mode="before")
    @classmethod
    def _coerce_unknown_strings(cls, v):
        if isinstance(v, str) and v.strip().lower() in _UNKNOWN_SENTINELS:
            return None
        return v

    @field_validator("researched_at", mode="before")
    @classmethod
    def _coerce_unknown_datetime(cls, v):
        if isinstance(v, str) and v.strip().lower() in _UNKNOWN_SENTINELS:
            return datetime.utcnow()
        return v
