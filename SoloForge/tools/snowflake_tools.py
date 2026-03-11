"""Snowflake tools: Read/write data + Cortex forecasting.

Mock mode uses an in-memory store + seed data from all mock JSON files.
Real mode uses Snowflake connector.
"""

import json
import uuid
import os
from typing import Type
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
from soloforge.tools.base import SoloForgeTool


# ─── In-memory mock store ────────────────────────────────────────────

_mock_store: dict[str, list] = {
    "leads": [],
    "proposals": [],
    "invoices": [],
    "agent_logs": [],
    "dossiers": [],
    "routing_decisions": [],
}

# Load seed data on module init
_SEED_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")


def _load_json_file(filename: str) -> dict:
    """Safely load a JSON file from the data directory."""
    filepath = os.path.join(_SEED_DATA_DIR, filename)
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            return json.load(f)
    return {}


def _load_seed_data():
    """Load all mock data into the in-memory store.

    Sources:
      - mock_invoices.json   → leads, proposals, invoices (original seed)
      - mock_gmail_leads.json    → processed_leads → leads table
      - mock_website_leads.json  → processed_leads → leads table
      - mock_linkedin_leads.json → processed_leads → leads table
      - mock_research_dossiers.json → dossiers table
      - mock_orchestrator.json      → routing_decisions table
    """
    # ── 1. Original seed data (leads, proposals, invoices) ──────────
    seed = _load_json_file("mock_invoices.json")
    base_leads = seed.get("leads", [])
    # Tag base leads with source
    for lead in base_leads:
        if "source" not in lead:
            lead["source"] = "seed"
        if "lead_id" not in lead:
            lead["lead_id"] = f"sf-seed-{lead.get('name', 'unknown').lower().replace(' ', '-').replace(chr(39), '')}"
    _mock_store["leads"] = list(base_leads)
    _mock_store["proposals"] = seed.get("proposals", [])
    _mock_store["invoices"] = seed.get("invoices", [])

    # ── 2. Gmail leads ──────────────────────────────────────────────
    gmail = _load_json_file("mock_gmail_leads.json")
    for lead in gmail.get("processed_leads", []):
        contact = lead.get("contact", {})
        _mock_store["leads"].append({
            "lead_id": lead.get("lead_id", ""),
            "source": "gmail",
            "name": contact.get("name", ""),
            "company": contact.get("company", ""),
            "email": contact.get("email", ""),
            "title": contact.get("title"),
            "industry": "",
            "intent_score": lead.get("intent_score", 0),
            "lead_type": lead.get("lead_type", "warm"),
            "action": lead.get("action", "nurture"),
            "is_past_client": lead.get("is_past_client", False),
            "days_since_contact": 0,
            "status": "active",
            "created_at": lead.get("timestamp", ""),
        })

    # ── 3. Website leads ────────────────────────────────────────────
    web = _load_json_file("mock_website_leads.json")
    for lead in web.get("processed_leads", []):
        contact = lead.get("contact", {})
        enrichment = lead.get("enrichment", {})
        _mock_store["leads"].append({
            "lead_id": lead.get("lead_id", ""),
            "source": "website",
            "name": contact.get("name", ""),
            "company": contact.get("company", ""),
            "email": contact.get("email", ""),
            "title": contact.get("title"),
            "industry": enrichment.get("industry", ""),
            "intent_score": lead.get("intent_score", 0),
            "lead_type": lead.get("lead_type", "warm"),
            "action": lead.get("action", "nurture"),
            "is_past_client": False,
            "days_since_contact": 0,
            "status": "active",
            "created_at": lead.get("timestamp", ""),
        })

    # ── 4. LinkedIn leads ───────────────────────────────────────────
    linkedin = _load_json_file("mock_linkedin_leads.json")
    for lead in linkedin.get("processed_leads", []):
        contact = lead.get("contact", {})
        enrichment = lead.get("linkedin_enrichment", {})
        _mock_store["leads"].append({
            "lead_id": lead.get("lead_id", ""),
            "source": "linkedin",
            "name": contact.get("name", ""),
            "company": contact.get("company", ""),
            "email": contact.get("email"),
            "title": contact.get("title"),
            "industry": enrichment.get("industry", ""),
            "intent_score": lead.get("intent_score", 0),
            "lead_type": lead.get("lead_type", "warm"),
            "action": lead.get("action", "nurture"),
            "is_past_client": False,
            "days_since_contact": 0,
            "status": "active",
            "created_at": lead.get("timestamp", ""),
        })

    # ── 5. Research dossiers ────────────────────────────────────────
    dossiers_data = _load_json_file("mock_research_dossiers.json")
    _mock_store["dossiers"] = dossiers_data.get("dossiers", [])

    # ── 6. Routing decisions ────────────────────────────────────────
    orchestrator = _load_json_file("mock_orchestrator.json")
    _mock_store["routing_decisions"] = orchestrator.get("routing_decisions", [])
    # Also store the pipeline summary for health queries
    _mock_store["_orchestrator_summary"] = orchestrator.get("summary", {})
    _mock_store["_pipeline_health"] = orchestrator.get("pipeline_health", {})
    _mock_store["_decision_rules"] = orchestrator.get("decision_rules", {})


# Load seed data when module is first imported
try:
    _load_seed_data()
except Exception:
    pass  # Seed data is optional


# ─── Snowflake Write Tool ───────────────────────────────────────────


class SnowflakeWriteInput(BaseModel):
    table: str = Field(description=(
        "Table name: 'leads', 'proposals', 'invoices', 'agent_logs', "
        "'dossiers', or 'routing_decisions'"
    ))
    data: str = Field(description="JSON string of the record to insert")


class SnowflakeWriteTool(SoloForgeTool):
    name: str = "snowflake_write"
    description: str = (
        "Write a record to Snowflake. Specify the table name (leads, proposals, "
        "invoices, agent_logs, dossiers, routing_decisions) and the data as a "
        "JSON string. Returns confirmation with the inserted record ID."
    )
    args_schema: Type[BaseModel] = SnowflakeWriteInput

    def _run_mock(self, **kwargs) -> str:
        table = kwargs.get("table", "unknown")
        data_str = kwargs.get("data", "{}")

        try:
            data = json.loads(data_str) if isinstance(data_str, str) else data_str
        except json.JSONDecodeError:
            data = {"raw": data_str}

        record_id = f"sf_{uuid.uuid4().hex[:12]}"
        data["_id"] = record_id
        data["_inserted_at"] = datetime.utcnow().isoformat()

        if table not in _mock_store:
            _mock_store[table] = []
        _mock_store[table].append(data)

        return json.dumps({
            "status": "inserted",
            "table": table,
            "record_id": record_id,
            "row_count": 1,
            "total_rows_in_table": len(_mock_store[table]),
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
            table = kwargs.get("table", "unknown")
            data = json.loads(kwargs.get("data", "{}"))

            columns = ", ".join(data.keys())
            placeholders = ", ".join(["%s"] * len(data))
            sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"

            cursor = conn.cursor()
            cursor.execute(sql, list(data.values()))
            conn.commit()
            cursor.close()
            conn.close()

            return json.dumps({"status": "inserted", "table": table, "row_count": 1}, indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Snowflake write error: {str(e)}]'


# ─── Snowflake Read Tool ────────────────────────────────────────────


class SnowflakeReadInput(BaseModel):
    query: str = Field(
        description=(
            "What to query. Use natural language like 'all invoices', "
            "'total revenue', 'clients not contacted in 60 days', "
            "'monthly revenue summary', 'all dossiers', 'routing decisions', "
            "'leads by source', 'pipeline health'. The tool interprets the intent."
        )
    )


class SnowflakeReadTool(SoloForgeTool):
    name: str = "snowflake_read"
    description: str = (
        "Query data from Snowflake. Describe what you need in natural language "
        "(e.g., 'all invoices', 'total revenue', 'monthly revenue breakdown', "
        "'all dossiers', 'routing decisions', 'leads by source', 'pipeline health'). "
        "Returns matching records as JSON."
    )
    args_schema: Type[BaseModel] = SnowflakeReadInput

    def _run_mock(self, **kwargs) -> str:
        query = kwargs.get("query", "").lower()

        # ── Invoice queries ────────────────────────────────────────
        if "invoice" in query:
            data = _mock_store.get("invoices", [])
            if "total" in query or "revenue" in query or "sum" in query:
                total = sum(inv.get("amount", 0) for inv in data)
                paid = sum(inv.get("amount", 0) for inv in data if inv.get("status") == "paid")
                outstanding = total - paid
                return json.dumps({
                    "total_invoiced": total,
                    "total_paid": paid,
                    "total_outstanding": outstanding,
                    "invoice_count": len(data),
                    "paid_count": sum(1 for inv in data if inv.get("status") == "paid"),
                    "source": "snowflake_mock",
                }, indent=2)
            return json.dumps({"invoices": data, "count": len(data), "source": "snowflake_mock"}, indent=2)

        # ── Dossier / research queries ─────────────────────────────
        elif "dossier" in query or "research" in query:
            data = _mock_store.get("dossiers", [])
            if "high confidence" in query or "top" in query:
                data = sorted(data, key=lambda d: d.get("confidence_score", 0), reverse=True)
                data = data[:5]
            # Return a summary-safe version (strip extended_dossier to reduce size)
            summary = []
            for d in data:
                summary.append({
                    "name": d.get("name", ""),
                    "company": d.get("company", ""),
                    "role": d.get("role", ""),
                    "email": d.get("email", ""),
                    "industry": d.get("industry", ""),
                    "confidence_score": d.get("confidence_score", 0),
                    "pain_points": d.get("pain_points", []),
                    "budget_signals": d.get("budget_signals", ""),
                    "data_sources": d.get("data_sources", []),
                    "researched_at": d.get("researched_at", ""),
                })
            return json.dumps({"dossiers": summary, "count": len(summary), "source": "snowflake_mock"}, indent=2)

        # ── Routing / decision queries ─────────────────────────────
        elif "routing" in query or "decision" in query or "route" in query:
            data = _mock_store.get("routing_decisions", [])
            # Flatten for readability
            summary = []
            for rd in data:
                decision = rd.get("routing_decision", {})
                summary.append({
                    "lead_id": rd.get("lead_id", ""),
                    "contact_name": rd.get("contact_name", ""),
                    "company": rd.get("company", ""),
                    "source": rd.get("source", ""),
                    "intent_score": rd.get("intent_score", 0),
                    "estimated_deal_value": rd.get("estimated_deal_value", ""),
                    "action": decision.get("action", ""),
                    "priority": decision.get("priority", ""),
                    "sla": decision.get("sla", ""),
                    "assigned_to": decision.get("assigned_to", ""),
                })
            return json.dumps({"routing_decisions": summary, "count": len(summary), "source": "snowflake_mock"}, indent=2)

        # ── Pipeline health queries ────────────────────────────────
        elif "pipeline" in query or "health" in query or "summary" in query:
            summary = _mock_store.get("_orchestrator_summary", {})
            health = _mock_store.get("_pipeline_health", {})
            rules = _mock_store.get("_decision_rules", {})
            invoices = _mock_store.get("invoices", [])
            total_paid = sum(inv.get("amount", 0) for inv in invoices if inv.get("status") == "paid")
            total_outstanding = sum(inv.get("amount", 0) for inv in invoices if inv.get("status") in ("sent", "overdue"))
            return json.dumps({
                "pipeline_summary": summary,
                "pipeline_health": health,
                "decision_rules": rules,
                "revenue_snapshot": {
                    "total_paid": total_paid,
                    "total_outstanding": total_outstanding,
                },
                "source": "snowflake_mock",
            }, indent=2)

        # ── Leads by source queries ────────────────────────────────
        elif "by source" in query or "source breakdown" in query or "source" in query and "lead" in query:
            data = _mock_store.get("leads", [])
            by_source = {}
            for lead in data:
                src = lead.get("source", "unknown")
                if src not in by_source:
                    by_source[src] = []
                by_source[src].append({
                    "name": lead.get("name", ""),
                    "company": lead.get("company", ""),
                    "intent_score": lead.get("intent_score", 0),
                    "action": lead.get("action", ""),
                    "lead_type": lead.get("lead_type", ""),
                })
            counts = {src: len(leads) for src, leads in by_source.items()}
            return json.dumps({
                "leads_by_source": by_source,
                "counts_by_source": counts,
                "total": len(data),
                "source": "snowflake_mock",
            }, indent=2)

        # ── Lead / client queries ──────────────────────────────────
        elif "lead" in query or "client" in query:
            data = _mock_store.get("leads", [])

            # Filter: hot leads
            if "hot" in query:
                data = [l for l in data if l.get("lead_type") == "hot" or l.get("intent_score", 0) >= 7]
                return json.dumps({"hot_leads": data, "count": len(data), "source": "snowflake_mock"}, indent=2)

            # Filter: stale / upsell candidates
            if "not contacted" in query or "stale" in query or "upsell" in query:
                stale = [l for l in data if l.get("days_since_contact", 0) > 60]
                return json.dumps({"stale_clients": stale, "count": len(stale), "source": "snowflake_mock"}, indent=2)

            # Filter: past clients
            if "past" in query:
                past = [l for l in data if l.get("is_past_client")]
                return json.dumps({"past_clients": past, "count": len(past), "source": "snowflake_mock"}, indent=2)

            return json.dumps({"leads": data, "count": len(data), "source": "snowflake_mock"}, indent=2)

        # ── Proposal queries ───────────────────────────────────────
        elif "proposal" in query:
            data = _mock_store.get("proposals", [])
            if "accepted" in query:
                data = [p for p in data if p.get("status") == "accepted"]
            elif "rejected" in query:
                data = [p for p in data if p.get("status") == "rejected"]
            return json.dumps({"proposals": data, "count": len(data), "source": "snowflake_mock"}, indent=2)

        # ── Revenue queries ────────────────────────────────────────
        elif "revenue" in query or "monthly" in query:
            invoices = _mock_store.get("invoices", [])
            total = sum(inv.get("amount", 0) for inv in invoices if inv.get("status") == "paid")
            return json.dumps({
                "total_revenue": total,
                "avg_deal_size": total / max(len(invoices), 1),
                "monthly_recurring": total / 6,  # rough MRR estimate
                "source": "snowflake_mock",
            }, indent=2)

        # ── Agent log queries ──────────────────────────────────────
        elif "log" in query or "agent" in query:
            data = _mock_store.get("agent_logs", [])
            return json.dumps({"agent_logs": data, "count": len(data), "source": "snowflake_mock"}, indent=2)

        # ── Fallback ───────────────────────────────────────────────
        else:
            return json.dumps({
                "message": (
                    f"Query '{query}' matched no specific table. "
                    f"Available tables: leads ({len(_mock_store.get('leads', []))} rows), "
                    f"proposals ({len(_mock_store.get('proposals', []))} rows), "
                    f"invoices ({len(_mock_store.get('invoices', []))} rows), "
                    f"dossiers ({len(_mock_store.get('dossiers', []))} rows), "
                    f"routing_decisions ({len(_mock_store.get('routing_decisions', []))} rows), "
                    f"agent_logs ({len(_mock_store.get('agent_logs', []))} rows)."
                ),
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
            cursor.execute(kwargs.get("query", "SELECT 1"))
            columns = [desc[0] for desc in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            cursor.close()
            conn.close()

            return json.dumps({"results": rows, "count": len(rows)}, indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Snowflake read error: {str(e)}]'


# ─── Snowflake Forecast Tool ────────────────────────────────────────


class SnowflakeForecastInput(BaseModel):
    months_ahead: int = Field(
        default=6, description="Number of months to forecast (default 6)"
    )


class SnowflakeForecastTool(SoloForgeTool):
    name: str = "snowflake_forecast"
    description: str = (
        "Run Cortex ML-powered revenue forecasting on historical invoice data. "
        "Returns predicted monthly revenue with confidence intervals "
        "for the specified number of months ahead."
    )
    args_schema: Type[BaseModel] = SnowflakeForecastInput

    def _run_mock(self, **kwargs) -> str:
        months_ahead = kwargs.get("months_ahead", 6)
        base_revenue = 15000.0
        growth_rate = 0.08  # 8% monthly growth

        forecast = []
        now = datetime.utcnow()
        for i in range(1, months_ahead + 1):
            month_date = now + timedelta(days=30 * i)
            predicted = base_revenue * ((1 + growth_rate) ** i)
            noise = predicted * 0.1  # 10% confidence band

            forecast.append({
                "month": month_date.strftime("%Y-%m"),
                "predicted_revenue": round(predicted, 2),
                "lower_bound": round(predicted - noise, 2),
                "upper_bound": round(predicted + noise, 2),
            })

        return json.dumps({
            "forecast": forecast,
            "model": "time_series_exponential_growth",
            "base_revenue": base_revenue,
            "growth_rate_monthly": f"{growth_rate * 100:.1f}%",
            "confidence_level": 0.9,
            "source": "snowflake_cortex_mock",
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
            months_ahead = kwargs.get("months_ahead", 6)
            cursor = conn.cursor()

            # Use Cortex forecasting function
            cursor.execute(f"""
                SELECT *
                FROM TABLE(
                    SNOWFLAKE.ML.FORECAST(
                        INPUT_DATA => SYSTEM$REFERENCE('TABLE', 'revenue_metrics'),
                        TIMESTAMP_COLNAME => 'date',
                        TARGET_COLNAME => 'total_revenue',
                        CONFIG_OBJECT => {{'prediction_interval': 0.9}}
                    )
                )
                LIMIT {months_ahead}
            """)

            columns = [desc[0] for desc in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            cursor.close()
            conn.close()

            return json.dumps({"forecast": rows, "source": "snowflake_cortex_real"}, indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Cortex forecast error: {str(e)}]'
