#!/usr/bin/env python3
"""Seed the real Snowflake DB with all SoloForge mock data.

Usage:
    python scripts/seed_snowflake.py              # Insert all seed data
    python scripts/seed_snowflake.py --dry-run    # Preview data without inserting
    python scripts/seed_snowflake.py --clean      # Truncate tables first, then insert
    python scripts/seed_snowflake.py --ddl        # Run DDL setup before seeding

Reads mock data from data/*.json and transforms into table-compatible rows.
"""

import argparse
import json
import os
import sys
from datetime import datetime

# ─── Project root ──────────────────────────────────────────────────
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
sys.path.insert(0, PROJECT_ROOT)

# ─── Load .env ─────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
except ImportError:
    pass


def get_connection():
    """Connect to Snowflake using settings from .env or soloforge config."""
    try:
        from soloforge.config.settings import settings
        import snowflake.connector

        return snowflake.connector.connect(
            account=settings.snowflake_account,
            user=settings.snowflake_user,
            password=settings.snowflake_password,
            database=settings.snowflake_database,
            schema=settings.snowflake_schema,
            warehouse=settings.snowflake_warehouse,
        )
    except Exception as e:
        print(f"[ERROR] Cannot connect to Snowflake: {e}")
        sys.exit(1)


def load_json(filename: str) -> dict:
    """Load a JSON file from the data directory."""
    filepath = os.path.join(DATA_DIR, filename)
    if not os.path.exists(filepath):
        print(f"  [SKIP] {filename} — file not found")
        return {}
    with open(filepath, "r") as f:
        return json.load(f)


# ─── Data Extractors ──────────────────────────────────────────────


def extract_leads() -> list[dict]:
    """Extract leads from all source files + mock_invoices.json into flat rows."""
    rows = []

    # Existing leads from mock_invoices.json
    seed = load_json("mock_invoices.json")
    for lead in seed.get("leads", []):
        rows.append({
            "lead_id": f"sf-seed-{lead['name'].lower().replace(' ', '-').replace(chr(39), '')}",
            "source": "seed",
            "name": lead["name"],
            "company": lead.get("company", ""),
            "email": lead.get("email", ""),
            "title": None,
            "linkedin_url": None,
            "industry": lead.get("industry", ""),
            "intent_score": 0,
            "lead_type": "warm",
            "action": "propose",
            "is_past_client": False,
            "days_since_contact": lead.get("days_since_contact", 0),
            "status": lead.get("status", "active"),
            "raw_message": None,
            "detection_metadata": None,
            "created_at": datetime.utcnow().isoformat(),
        })

    # Gmail leads
    gmail = load_json("mock_gmail_leads.json")
    for lead in gmail.get("processed_leads", []):
        contact = lead.get("contact", {})
        meta = lead.get("detection_metadata", {})
        rows.append({
            "lead_id": lead["lead_id"],
            "source": "gmail",
            "name": contact.get("name", ""),
            "company": contact.get("company", ""),
            "email": contact.get("email", ""),
            "title": contact.get("title"),
            "linkedin_url": contact.get("linkedin_url"),
            "industry": meta.get("industry", ""),
            "intent_score": lead.get("intent_score", 0),
            "lead_type": lead.get("lead_type", "warm"),
            "action": lead.get("action", "nurture"),
            "is_past_client": lead.get("is_past_client", False),
            "days_since_contact": 0,
            "status": "active",
            "raw_message": lead.get("raw_message", ""),
            "detection_metadata": json.dumps(meta),
            "created_at": lead.get("timestamp", datetime.utcnow().isoformat()),
        })

    # Website leads
    web = load_json("mock_website_leads.json")
    for lead in web.get("processed_leads", []):
        contact = lead.get("contact", {})
        enrichment = lead.get("enrichment", {})
        rows.append({
            "lead_id": lead["lead_id"],
            "source": "website",
            "name": contact.get("name", ""),
            "company": contact.get("company", ""),
            "email": contact.get("email", ""),
            "title": contact.get("title"),
            "linkedin_url": contact.get("linkedin_url"),
            "industry": enrichment.get("industry", ""),
            "intent_score": lead.get("intent_score", 0),
            "lead_type": lead.get("lead_type", "warm"),
            "action": lead.get("action", "nurture"),
            "is_past_client": False,
            "days_since_contact": 0,
            "status": "active",
            "raw_message": lead.get("raw_message", ""),
            "detection_metadata": json.dumps(enrichment),
            "created_at": lead.get("timestamp", datetime.utcnow().isoformat()),
        })

    # LinkedIn leads
    linkedin = load_json("mock_linkedin_leads.json")
    for lead in linkedin.get("processed_leads", []):
        contact = lead.get("contact", {})
        enrichment = lead.get("linkedin_enrichment", {})
        scoring = lead.get("scoring_breakdown", {})
        rows.append({
            "lead_id": lead["lead_id"],
            "source": "linkedin",
            "name": contact.get("name", ""),
            "company": contact.get("company", ""),
            "email": contact.get("email"),
            "title": contact.get("title"),
            "linkedin_url": contact.get("linkedin_url"),
            "industry": enrichment.get("industry", ""),
            "intent_score": lead.get("intent_score", 0),
            "lead_type": lead.get("lead_type", "warm"),
            "action": lead.get("action", "nurture"),
            "is_past_client": False,
            "days_since_contact": 0,
            "status": "active",
            "raw_message": lead.get("raw_message", ""),
            "detection_metadata": json.dumps({**enrichment, "scoring": scoring}),
            "created_at": lead.get("timestamp", datetime.utcnow().isoformat()),
        })

    return rows


def extract_proposals() -> list[dict]:
    """Extract proposals from mock_invoices.json."""
    seed = load_json("mock_invoices.json")
    rows = []
    for p in seed.get("proposals", []):
        rows.append({
            "id": p["id"],
            "lead_name": p["lead_name"],
            "company": p.get("company", ""),
            "lead_email": None,
            "price": p["price"],
            "status": p.get("status", "draft"),
            "scope_summary": None,
            "deliverables": None,
            "timeline_weeks": None,
            "created_at": p.get("created_at", datetime.utcnow().strftime("%Y-%m-%d")),
        })
    return rows


def extract_invoices() -> list[dict]:
    """Extract invoices from mock_invoices.json."""
    seed = load_json("mock_invoices.json")
    rows = []
    for inv in seed.get("invoices", []):
        rows.append({
            "id": inv["id"],
            "lead_name": inv["lead_name"],
            "company": inv.get("company", ""),
            "lead_email": None,
            "amount": inv["amount"],
            "currency": "USD",
            "status": inv.get("status", "draft"),
            "scope_summary": None,
            "skyfire_invoice_id": None,
            "payment_url": None,
            "human_approved": inv.get("status") in ("sent", "paid"),
            "created_at": inv.get("created_at"),
            "sent_at": inv.get("created_at") if inv.get("status") in ("sent", "paid", "overdue") else None,
            "paid_at": inv.get("paid_at"),
        })
    return rows


def extract_dossiers() -> list[dict]:
    """Extract research dossiers."""
    data = load_json("mock_research_dossiers.json")
    rows = []
    for d in data.get("dossiers", []):
        rows.append({
            "lead_id": d.get("_lead_id", ""),
            "source": d.get("_source", ""),
            "name": d["name"],
            "company": d.get("company", ""),
            "role": d.get("role", ""),
            "email": d.get("email", ""),
            "linkedin_url": d.get("linkedin_url"),
            "industry": d.get("industry", ""),
            "company_size": d.get("company_size"),
            "pain_points": json.dumps(d.get("pain_points", [])),
            "recent_activity": json.dumps(d.get("recent_activity", [])),
            "budget_signals": d.get("budget_signals"),
            "competitor_tools": json.dumps(d.get("competitor_tools", [])),
            "data_sources": json.dumps(d.get("data_sources", [])),
            "confidence_score": d.get("confidence_score", 0.0),
            "raw_input": d.get("raw_input", ""),
            "extended_dossier": json.dumps(d.get("extended_dossier", {})),
            "researched_at": d.get("researched_at", datetime.utcnow().isoformat()),
        })
    return rows


def extract_routing_decisions() -> list[dict]:
    """Extract routing decisions from orchestrator."""
    data = load_json("mock_orchestrator.json")
    rows = []
    for rd in data.get("routing_decisions", []):
        decision = rd.get("routing_decision", {})
        rows.append({
            "lead_id": rd["lead_id"],
            "source": rd.get("source", ""),
            "contact_name": rd.get("contact_name", ""),
            "company": rd.get("company", ""),
            "intent_score": rd.get("intent_score", 0),
            "estimated_deal_value": rd.get("estimated_deal_value", ""),
            "is_past_client": rd.get("is_past_client", False),
            "action": decision.get("action", rd.get("action", "")),
            "priority": decision.get("priority", ""),
            "sla": decision.get("sla", ""),
            "assigned_to": decision.get("assigned_to", ""),
            "notes": decision.get("notes", ""),
            "rule_matched": rd.get("rule_matched", ""),
            "nurture_schedule": json.dumps(rd.get("nurture_schedule")) if rd.get("nurture_schedule") else None,
            "upsell_context": json.dumps(rd.get("upsell_context")) if rd.get("upsell_context") else None,
            "routed_at": rd.get("routed_at", datetime.utcnow().isoformat()),
        })
    return rows


def extract_pipeline_health() -> list[dict]:
    """Extract pipeline health snapshot from orchestrator summary."""
    data = load_json("mock_orchestrator.json")
    summary = data.get("summary", {})
    actions = summary.get("leads_by_action", {})

    seed = load_json("mock_invoices.json")
    invoices = seed.get("invoices", [])
    total_invoiced = sum(inv.get("amount", 0) for inv in invoices)
    total_paid = sum(inv.get("amount", 0) for inv in invoices if inv.get("status") == "paid")
    total_outstanding = total_invoiced - total_paid

    proposals = seed.get("proposals", [])
    accepted = sum(1 for p in proposals if p.get("status") == "accepted")
    close_rate = round(accepted / max(len(proposals), 1), 4)

    return [{
        "total_leads": summary.get("total_leads_processed", 0),
        "propose_count": actions.get("propose", 0),
        "nurture_count": actions.get("nurture", 0),
        "disqualify_count": actions.get("disqualify", 0),
        "upsell_count": actions.get("upsell", 0),
        "total_pipeline_value": 234000.0,  # from orchestrator pipeline_health
        "total_invoiced": total_invoiced,
        "total_paid": total_paid,
        "total_outstanding": total_outstanding,
        "close_rate": close_rate,
    }]


# ─── Inserter ──────────────────────────────────────────────────────


def insert_rows(cursor, table: str, rows: list[dict], dry_run: bool = False):
    """Insert rows into a Snowflake table."""
    if not rows:
        print(f"  [{table}] No rows to insert.")
        return

    columns = list(rows[0].keys())
    col_str = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})"

    print(f"  [{table}] {len(rows)} rows — columns: {', '.join(columns)}")

    if dry_run:
        # Show first 2 rows as preview
        for i, row in enumerate(rows[:2]):
            print(f"    Row {i+1}: {json.dumps({k: str(v)[:60] for k, v in row.items()}, indent=6)}")
        if len(rows) > 2:
            print(f"    ... and {len(rows) - 2} more rows")
        return

    for row in rows:
        values = [row.get(col) for col in columns]
        cursor.execute(sql, values)

    print(f"    Inserted {len(rows)} rows.")


# ─── Main ──────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="Seed SoloForge Snowflake DB")
    parser.add_argument("--dry-run", action="store_true", help="Preview data without inserting")
    parser.add_argument("--clean", action="store_true", help="Truncate tables before inserting")
    parser.add_argument("--ddl", action="store_true", help="Run DDL setup before seeding")
    args = parser.parse_args()

    print("=" * 60)
    print("  SoloForge — Snowflake Seed Script")
    print(f"  Mode: {'DRY RUN' if args.dry_run else 'LIVE INSERT'}")
    print("=" * 60)

    # Extract all data
    print("\n[1/7] Extracting leads from all sources...")
    leads = extract_leads()
    print(f"  Total leads: {len(leads)}")

    print("\n[2/7] Extracting proposals...")
    proposals = extract_proposals()
    print(f"  Total proposals: {len(proposals)}")

    print("\n[3/7] Extracting invoices...")
    invoices = extract_invoices()
    print(f"  Total invoices: {len(invoices)}")

    print("\n[4/7] Extracting research dossiers...")
    dossiers = extract_dossiers()
    print(f"  Total dossiers: {len(dossiers)}")

    print("\n[5/7] Extracting routing decisions...")
    routing = extract_routing_decisions()
    print(f"  Total routing decisions: {len(routing)}")

    print("\n[6/7] Extracting pipeline health...")
    health = extract_pipeline_health()
    print(f"  Total snapshots: {len(health)}")

    if args.dry_run:
        print("\n" + "=" * 60)
        print("  DRY RUN — Preview of data to be inserted:")
        print("=" * 60)
        for table, rows in [
            ("LEADS", leads), ("PROPOSALS", proposals), ("INVOICES", invoices),
            ("DOSSIERS", dossiers), ("ROUTING_DECISIONS", routing),
            ("PIPELINE_HEALTH", health),
        ]:
            print(f"\n  Table: {table}")
            insert_rows(None, table, rows, dry_run=True)
        print("\n  DRY RUN complete. No data was inserted.")
        return

    # Connect and insert
    print("\n[7/7] Connecting to Snowflake...")
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Run DDL if requested
        if args.ddl:
            ddl_path = os.path.join(PROJECT_ROOT, "scripts", "snowflake_setup.sql")
            print(f"  Running DDL from {ddl_path}...")
            with open(ddl_path, "r") as f:
                ddl = f.read()
            # Split by semicolons and execute each statement
            for stmt in ddl.split(";"):
                stmt = stmt.strip()
                if stmt and not stmt.startswith("--"):
                    cursor.execute(stmt)
            print("  DDL executed successfully.")

        # Clean if requested
        if args.clean:
            print("\n  Truncating tables...")
            for table in ["LEADS", "PROPOSALS", "INVOICES", "DOSSIERS",
                          "ROUTING_DECISIONS", "AGENT_LOGS", "PIPELINE_HEALTH"]:
                cursor.execute(f"TRUNCATE TABLE IF EXISTS {table}")
                print(f"    Truncated {table}")

        # Insert data
        print("\n  Inserting seed data...")
        insert_rows(cursor, "LEADS", leads)
        insert_rows(cursor, "PROPOSALS", proposals)
        insert_rows(cursor, "INVOICES", invoices)
        insert_rows(cursor, "DOSSIERS", dossiers)
        insert_rows(cursor, "ROUTING_DECISIONS", routing)
        insert_rows(cursor, "PIPELINE_HEALTH", health)

        conn.commit()
        print("\n  All data committed successfully!")

    except Exception as e:
        print(f"\n  [ERROR] {e}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    print("\n" + "=" * 60)
    print("  Seed complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
