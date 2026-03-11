"""Pydantic data contracts for inter-agent communication."""

from soloforge.contracts.lead_dossier import LeadDossier
from soloforge.contracts.proposal import Proposal
from soloforge.contracts.invoice_record import InvoiceRecord, InvoiceStatus
from soloforge.contracts.revenue_snapshot import (
    RevenueSnapshot,
    ForecastPoint,
    UpsellOpportunity,
)

__all__ = [
    "LeadDossier",
    "Proposal",
    "InvoiceRecord",
    "InvoiceStatus",
    "RevenueSnapshot",
    "ForecastPoint",
    "UpsellOpportunity",
]
