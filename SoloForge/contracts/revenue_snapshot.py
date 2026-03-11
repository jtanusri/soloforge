"""RevenueSnapshot — Output of Revenue Analyst (WS4), displayed on dashboard."""

from pydantic import BaseModel, Field
from datetime import datetime


class ForecastPoint(BaseModel):
    """A single point in the revenue forecast."""

    month: str = Field(description="YYYY-MM format")
    predicted_revenue: float = Field(description="Predicted revenue for this month")
    lower_bound: float = Field(description="Lower confidence bound")
    upper_bound: float = Field(description="Upper confidence bound")


class UpsellOpportunity(BaseModel):
    """A proactively identified upsell opportunity."""

    client_name: str = Field(description="Client to upsell")
    company: str = Field(description="Client's company")
    current_contract_value: float = Field(description="Current engagement value")
    suggested_upsell: str = Field(description="What to upsell")
    estimated_additional_revenue: float = Field(description="Potential additional $")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in this opp")
    reasoning: str = Field(default="", description="Why this is a good opportunity")


class RevenueSnapshot(BaseModel):
    """Comprehensive revenue analytics and forecast."""

    total_revenue: float = Field(description="Total revenue collected to date")
    outstanding_invoices: float = Field(description="Total unpaid invoice amount")
    outstanding_count: int = Field(description="Number of unpaid invoices")
    monthly_recurring: float = Field(description="Estimated MRR")
    avg_deal_size: float = Field(default=0.0, description="Average deal size")
    close_rate: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Proposal to invoice close rate"
    )
    forecast: list[ForecastPoint] = Field(
        default_factory=list, description="6-month revenue forecast"
    )
    upsell_opportunities: list[UpsellOpportunity] = Field(
        default_factory=list, description="Proactive upsell suggestions"
    )
    insights: list[str] = Field(
        default_factory=list,
        description="Key insights and recommendations from the analyst",
    )
    snapshot_at: datetime = Field(default_factory=datetime.utcnow)
