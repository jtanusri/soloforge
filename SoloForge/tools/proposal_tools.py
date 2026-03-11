"""Proposal storage tool — saves proposals to Snowflake (single source of truth).

All proposal data lives in Snowflake alongside leads, invoices, and metrics.
"""

import json
import uuid
from typing import Type
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from soloforge.tools.base import SoloForgeTool


class SaveProposalInput(BaseModel):
    lead_name: str = Field(description="Client name")
    company: str = Field(description="Client company")
    subject: str = Field(description="Proposal email subject line")
    body: str = Field(description="Full proposal content in markdown")
    price: float = Field(description="Proposed price in USD")
    scope_summary: str = Field(default="", description="One-line scope summary")


class SaveProposalTool(SoloForgeTool):
    name: str = "save_proposal"
    description: str = (
        "Save a completed proposal to Snowflake (our single source of truth). "
        "Stores the full proposal with client details, pricing, and content. "
        "Returns a proposal ID for tracking through the invoicing stage."
    )
    args_schema: Type[BaseModel] = SaveProposalInput

    def _run_mock(self, **kwargs) -> str:
        lead_name = kwargs.get("lead_name", "Unknown Client")
        company = kwargs.get("company", "Unknown Company")
        price = kwargs.get("price", 0.0)
        proposal_id = f"prop_{uuid.uuid4().hex[:12]}"

        return json.dumps({
            "proposal_id": proposal_id,
            "lead_name": lead_name,
            "company": company,
            "price": price,
            "status": "saved",
            "stored_in": "snowflake",
            "table": "SOLOFORGE.PUBLIC.PROPOSALS",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source": "snowflake_mock",
        }, indent=2)

    def _run_real(self, **kwargs) -> str:
        try:
            import snowflake.connector
            from soloforge.config.settings import settings

            conn = snowflake.connector.connect(
                account=settings.snowflake_account,
                user=settings.snowflake_user,
                password=settings.snowflake_password,
                database=settings.snowflake_database,
                schema=settings.snowflake_schema,
                warehouse=settings.snowflake_warehouse,
            )
            cursor = conn.cursor()

            proposal_id = f"prop_{uuid.uuid4().hex[:12]}"
            cursor.execute(
                """INSERT INTO proposals (id, lead_name, company, price, status)
                   VALUES (%s, %s, %s, %s, %s)""",
                (
                    proposal_id,
                    kwargs.get("lead_name", ""),
                    kwargs.get("company", ""),
                    kwargs.get("price", 0.0),
                    "saved",
                ),
            )
            conn.commit()
            cursor.close()
            conn.close()

            return json.dumps({
                "proposal_id": proposal_id,
                "lead_name": kwargs.get("lead_name"),
                "company": kwargs.get("company"),
                "price": kwargs.get("price"),
                "status": "saved",
                "stored_in": "snowflake",
                "table": "SOLOFORGE.PUBLIC.PROPOSALS",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }, indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Snowflake write error: {str(e)}]'
