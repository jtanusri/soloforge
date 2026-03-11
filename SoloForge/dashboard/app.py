"""SoloForge Dashboard — Main Streamlit entry point.

Run: cd /path/to/SoloForge && streamlit run soloforge/dashboard/app.py
"""

import sys
import os

# Ensure the project root is on sys.path so 'soloforge' is importable
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# Load .env BEFORE any other soloforge imports (so ANTHROPIC_API_KEY is available)
from dotenv import load_dotenv

_env_path = os.path.join(_project_root, ".env")
load_dotenv(_env_path, override=True)

import streamlit as st
import threading
import time
from datetime import datetime, timezone

# ─── Page Config ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="SoloForge — Autonomous COO",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Thread-safe shared state ───────────────────────────────────────

if "_shared" not in st.session_state:
    st.session_state._shared = {
        "pipeline_status": {
            "research": "idle",
            "proposal": "idle",
            "invoice": "idle",
            "analysis": "idle",
        },
        "agent_activity": {
            "research": {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
            "proposal": {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
            "invoice":  {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
            "analysis": {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
        },
        "timeline_events": [],
        "agent_logs": [],
        "crew_running": False,
        "crew_result": None,
        "task_outputs": {},
        "run_history": [],
        "error": None,
    }

_shared = st.session_state._shared

# ─── Initialize remaining Session State ─────────────────────────────
if "approval_pending" not in st.session_state:
    st.session_state.approval_pending = False

if "pending_invoice" not in st.session_state:
    st.session_state.pending_invoice = None

if "show_rejection_feedback" not in st.session_state:
    st.session_state.show_rejection_feedback = False


# ─── Import Components ───────────────────────────────────────────────
from soloforge.dashboard.components.sidebar import render_sidebar
from soloforge.dashboard.components.kpi_cards import render_kpis
from soloforge.dashboard.components.agent_cards import render_agent_cards
from soloforge.dashboard.components.activity_feed import render_activity_feed
from soloforge.dashboard.components.approval_modal import render_approval_modal
from soloforge.dashboard.components.charts import (
    render_forecast_chart,
    render_upsell_table,
    render_insights,
)


# ─── Sub-task definitions per agent stage ────────────────────────────

STAGE_SUB_TASKS = {
    "research": [
        {"name": "Searching LinkedIn profile", "emoji": "💼", "duration": 3},
        {"name": "Scanning web for company news", "emoji": "🌐", "duration": 4},
        {"name": "Checking email history", "emoji": "✉️", "duration": 2},
        {"name": "Compiling lead dossier", "emoji": "📋", "duration": 3},
    ],
    "proposal": [
        {"name": "Analyzing pain points", "emoji": "🧠", "duration": 3},
        {"name": "Drafting proposal email", "emoji": "📄", "duration": 5},
        {"name": "Setting pricing strategy", "emoji": "💰", "duration": 2},
        {"name": "Saving to Snowflake", "emoji": "💾", "duration": 2},
    ],
    "invoice": [
        {"name": "Creating Skyfire invoice", "emoji": "🧾", "duration": 2},
        {"name": "Awaiting human approval", "emoji": "⏳", "duration": 5},
        {"name": "Sending invoice to client", "emoji": "📨", "duration": 2},
        {"name": "Processing platform fee", "emoji": "🏦", "duration": 2},
    ],
    "analysis": [
        {"name": "Querying Snowflake metrics", "emoji": "🗄️", "duration": 3},
        {"name": "Running forecast model", "emoji": "📈", "duration": 4},
        {"name": "Identifying upsell opportunities", "emoji": "🎯", "duration": 3},
        {"name": "Generating insights", "emoji": "💡", "duration": 2},
    ],
}

STAGE_AGENT_NAMES = {
    "research": "Lead Research Analyst",
    "proposal": "Proposal Writer",
    "invoice": "Invoice Manager",
    "analysis": "Revenue Analyst",
}


# ─── Crew Runner ─────────────────────────────────────────────────────


def run_crew_in_background(lead_input: str):
    """Run the SoloForge crew in a background thread with activity tracking."""

    shared = _shared

    def _now() -> str:
        return datetime.now(timezone.utc).strftime("%H:%M:%S")

    def _try_parse_raw(raw) -> dict:
        """Try to parse CrewAI raw output as JSON dict, else wrap it."""
        if isinstance(raw, dict):
            return raw
        import json as _json
        try:
            parsed = _json.loads(str(raw))
            if isinstance(parsed, dict):
                return parsed
        except (ValueError, TypeError):
            pass
        return {"raw": str(raw)}

    def _extract_task_data(task_output) -> dict:
        """Extract structured dict from a CrewAI TaskOutput.

        Checks pydantic → json_dict → raw JSON → wrapped raw string.
        """
        # 1. Pydantic model (best quality)
        if hasattr(task_output, "pydantic") and task_output.pydantic:
            try:
                return task_output.pydantic.model_dump()
            except Exception:
                pass
        # 2. Pre-parsed json_dict
        if hasattr(task_output, "json_dict") and task_output.json_dict:
            if isinstance(task_output.json_dict, dict):
                return task_output.json_dict
        # 3. Raw string → try JSON
        if hasattr(task_output, "raw"):
            return _try_parse_raw(task_output.raw)
        return {"raw": str(task_output)}

    def _add_log(agent: str, message: str):
        shared["agent_logs"].append({
            "timestamp": _now(),
            "agent": agent,
            "message": message,
        })

    def _add_timeline(agent_key: str, description: str, emoji: str = "●",
                      status: str = "complete"):
        shared["timeline_events"].append({
            "timestamp": _now(),
            "agent": agent_key,
            "description": description,
            "emoji": emoji,
            "status": status,
        })

    def _update_activity(stage: str, action: str, sub_task_idx: int = -1,
                         progress: float = 0.0, status: str = "running"):
        """Update agent activity card for a given stage."""
        sub_tasks_def = STAGE_SUB_TASKS.get(stage, [])
        sub_tasks = []
        for i, st_def in enumerate(sub_tasks_def):
            if i < sub_task_idx:
                sub_tasks.append({"name": st_def["name"], "status": "complete"})
            elif i == sub_task_idx:
                sub_tasks.append({"name": st_def["name"], "status": "running"})
            else:
                sub_tasks.append({"name": st_def["name"], "status": "pending"})

        shared["agent_activity"][stage] = {
            "status": status,
            "action": action,
            "sub_tasks": sub_tasks,
            "progress": progress,
        }

    def _simulate_stage(stage: str, lead_input_text: str = ""):
        """Simulate sub-task activity for a stage while CrewAI runs."""
        agent_name = STAGE_AGENT_NAMES[stage]
        sub_tasks = STAGE_SUB_TASKS[stage]

        shared["pipeline_status"][stage] = "running"
        _add_log(agent_name, f"Starting {stage} phase...")
        _add_timeline(stage, f"Starting {stage} phase", "🚀", "running")

        for i, sub_task in enumerate(sub_tasks):
            progress = (i + 0.5) / len(sub_tasks)
            _update_activity(stage, sub_task["name"], i, progress, "running")
            _add_log(agent_name, sub_task["name"])
            _add_timeline(stage, sub_task["name"], sub_task["emoji"], "running")
            time.sleep(sub_task["duration"])
            # Mark this sub-task done in timeline
            if shared["timeline_events"]:
                shared["timeline_events"][-1]["status"] = "complete"

        # Stage complete
        _update_activity(stage, "Complete!", len(sub_tasks), 1.0, "complete")
        shared["pipeline_status"][stage] = "complete"
        _add_log(agent_name, f"{stage.title()} phase complete!")
        _add_timeline(stage, f"{stage.title()} complete ✓", "✅", "complete")

        # Populate task_outputs with mock data so KPIs + cards update progressively
        _populate_mock_output(stage, lead_input_text)

    def _parse_lead_input(lead_input_text: str) -> dict:
        """Extract name, company, role, and email from raw lead input.

        Handles formats like:
          "Jane Smith, VP of Eng at TechNova - jane@technova.io"
          "john.doe@acme.com"
          "Sarah Chen at DataFlow Inc."
        """
        import re
        text = lead_input_text.strip()
        info: dict = {"name": "", "company": "", "role": "", "email": "", "first_name": ""}

        # Extract email
        email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', text)
        if email_match:
            info["email"] = email_match.group()
            # Guess name from email if nothing else
            local = info["email"].split("@")[0]
            parts = re.split(r'[._]', local)
            info["name"] = " ".join(p.capitalize() for p in parts if p)

        # Extract company after "at" or "@ "
        at_match = re.search(r'\bat\b\s+(.+?)(?:\s*[-–—,]|$)', text, re.IGNORECASE)
        if at_match:
            info["company"] = at_match.group(1).strip().rstrip(".-–—, ")

        # Extract name: take text before first comma, " - ", or "at"
        name_text = re.split(r'\s*[,\-–—]\s*|\s+at\s+', text, flags=re.IGNORECASE)[0].strip()
        # Remove email if it ended up in name_text
        name_text = re.sub(r'[\w.+-]+@[\w-]+\.[\w.]+', '', name_text).strip()
        if name_text and not name_text.startswith("http"):
            info["name"] = name_text

        # Extract role: text between name and "at"
        role_match = re.search(
            r'(?:' + re.escape(info["name"]) + r')\s*[,\-–—]\s*(.+?)\s+at\s+',
            text, re.IGNORECASE
        )
        if role_match:
            info["role"] = role_match.group(1).strip().rstrip(",-–— ")

        info["first_name"] = info["name"].split()[0] if info["name"] else "there"

        # Defaults
        if not info["company"]:
            info["company"] = "their company"
        if not info["role"]:
            info["role"] = "Senior Leader"
        if not info["email"]:
            slug = info["name"].lower().replace(" ", ".") if info["name"] else "contact"
            info["email"] = f"{slug}@{info['company'].lower().split()[0].replace(',','')}.com"

        return info

    def _derive_mock_price(name: str) -> float:
        """Derive a varied but deterministic deal price from the lead name.

        Returns a value between $8,000 and $35,000 so each lead produces
        a visibly different forecast.
        """
        h = sum(ord(c) for c in name) if name else 0
        # Map hash into $8k-$35k range in $500 steps
        return round(8000 + (h % 55) * 500, -2)

    def _derive_mock_weeks(price: float) -> int:
        """Derive engagement timeline from price."""
        if price < 12000:
            return 4
        if price < 20000:
            return 6
        if price < 28000:
            return 8
        return 10

    def _populate_mock_output(stage: str, lead_input_text: str):
        """Populate shared task_outputs with mock data for a completed stage.

        Parses the actual lead input so names, companies, and emails
        reflect what the user typed (instead of hardcoded placeholders).
        Deal price is derived from the lead name so each lead produces
        different KPIs, chart numbers, and insights.

        For the analysis stage, metrics are computed dynamically from the seed
        data in ``data/mock_invoices.json`` plus the new invoice.
        """
        lead = _parse_lead_input(lead_input_text)
        name = lead["name"]
        company = lead["company"]
        email = lead["email"]
        role = lead["role"]
        first = lead["first_name"]
        price = _derive_mock_price(name)
        weeks = _derive_mock_weeks(price)

        if stage == "research":
            shared["task_outputs"]["research"] = {
                "name": name,
                "company": company,
                "role": role,
                "email": email,
                "linkedin_url": f"https://linkedin.com/in/{name.lower().replace(' ', '')}",
                "industry": "B2B SaaS",
                "company_size": "200-500 employees",
                "pain_points": [
                    "Struggling with developer productivity tooling",
                    "High infrastructure costs on AWS",
                    "Need for better CI/CD pipeline automation",
                ],
                "recent_activity": [
                    "Posted about scaling challenges on LinkedIn",
                    f"{company} raised Series B ($25M) last month",
                    "Hiring 50 new engineers",
                ],
                "budget_signals": f"Recent $25M fundraise at {company} suggests budget for tooling investments",
                "competitor_tools": ["GitHub Actions", "Datadog", "PagerDuty"],
                "confidence_score": 0.85,
                "raw_input": lead_input_text,
            }
        elif stage == "proposal":
            shared["task_outputs"]["proposal"] = {
                "lead_name": name,
                "lead_company": company,
                "lead_email": email,
                "subject": f"Cut your CI/CD costs by 40% — custom proposal for {company}",
                "body": (
                    f"Hi {first},\n\n"
                    f"I saw {company}'s recent Series B announcement — congrats! "
                    "With 50 new engineers coming on board, your CI/CD pipeline costs "
                    "are about to skyrocket.\n\n"
                    "**Proposed engagement:**\n"
                    "- Pipeline audit and optimization roadmap\n"
                    "- Migration implementation\n"
                    "- Team training and handoff\n\n"
                    f"Investment: ${price:,.0f} over {weeks} weeks\n\n"
                    "Best,\nSoloForge"
                ),
                "price": price,
                "scope_summary": "CI/CD pipeline audit, optimization, and migration",
                "deliverables": [
                    "Pipeline audit report",
                    "Optimization roadmap",
                    "Migration implementation",
                    "Team training sessions",
                ],
                "timeline_weeks": weeks,
                "proposal_id": "prop_mock_abc123",
            }
        elif stage == "invoice":
            shared["task_outputs"]["invoice"] = {
                "lead_name": name,
                "lead_company": company,
                "lead_email": email,
                "skyfire_invoice_id": "sf_inv_mock_test123",
                "amount": price,
                "currency": "usd",
                "status": "sent",
                "scope_summary": "CI/CD pipeline optimization",
                "human_approved": True,
                "payment_url": "https://pay.skyfire.xyz/sf_tok_mock_test123",
            }
        elif stage == "analysis":
            shared["task_outputs"]["analysis"] = _compute_analysis_from_seed()
            # Also set crew_result so KPIs switch to "full snapshot" mode
            shared["crew_result"] = shared["task_outputs"]["analysis"]

    def _compute_analysis_from_seed() -> dict:
        """Compute RevenueSnapshot from seed data + new pipeline invoice.

        Reads ``data/mock_invoices.json`` (same source as SnowflakeReadTool),
        appends the new invoice from this run, then calculates every metric.
        The new deal's amount directly influences the forecast baseline so
        each lead produces visibly different chart output.
        """
        import json as _json
        seed_file = os.path.join(_project_root, "data", "mock_invoices.json")
        invoices: list[dict] = []
        proposals: list[dict] = []
        leads: list[dict] = []
        try:
            with open(seed_file, "r") as f:
                seed = _json.load(f)
                invoices = list(seed.get("invoices", []))
                proposals = list(seed.get("proposals", []))
                leads = list(seed.get("leads", []))
        except Exception:
            pass

        # Append the new invoice from this pipeline run
        new_inv = shared["task_outputs"].get("invoice", {})
        new_deal_amount = 0.0
        if new_inv:
            new_deal_amount = new_inv.get("amount", 0)
            invoices.append({
                "lead_name": new_inv.get("lead_name", ""),
                "company": new_inv.get("lead_company", ""),
                "amount": new_deal_amount,
                "status": new_inv.get("status", "sent"),
            })

        # ── Revenue metrics ───────────────────────────────────────
        paid = [inv for inv in invoices if inv.get("status") == "paid"]
        outstanding_list = [inv for inv in invoices if inv.get("status") in ("sent", "overdue")]

        total_revenue = sum(inv.get("amount", 0) for inv in paid)
        total_outstanding = sum(inv.get("amount", 0) for inv in outstanding_list)
        total_invoiced = sum(inv.get("amount", 0) for inv in invoices)
        avg_deal = total_invoiced / max(len(invoices), 1)
        mrr = total_revenue / max(len(paid), 1)

        # Close rate: accepted proposals / total proposals (incl. this run's)
        accepted = sum(1 for p in proposals if p.get("status") == "accepted")
        total_props = len(proposals) + 1   # +1 for the new proposal
        accepted += 1                       # new proposal was accepted → invoice sent
        close_rate = round(accepted / max(total_props, 1), 2)

        # ── 6-month forecast ──────────────────────────────────────
        # Factor the new deal into the baseline so each lead visibly
        # changes the chart.  We model it as: historical MRR + the new
        # deal spread over 3 months (a short engagement billing cycle).
        from datetime import timedelta as _td
        deal_monthly_bump = new_deal_amount / 3.0 if new_deal_amount else 0.0
        base_revenue = mrr + deal_monthly_bump
        growth_rate = 0.08
        now_dt = datetime.now(timezone.utc)
        forecast = []
        for i in range(1, 7):
            month_date = now_dt + _td(days=30 * i)
            # New deal impact tapers after 3 months
            deal_factor = deal_monthly_bump if i <= 3 else deal_monthly_bump * 0.3
            predicted = (mrr + deal_factor) * ((1 + growth_rate) ** i)
            noise = predicted * 0.10
            forecast.append({
                "month": month_date.strftime("%Y-%m"),
                "predicted_revenue": round(predicted, 2),
                "lower_bound": round(predicted - noise, 2),
                "upper_bound": round(predicted + noise, 2),
            })

        # ── Upsell: stale clients (>60 days since contact) ──
        stale = [l for l in leads if l.get("days_since_contact", 0) > 60]
        upsells = []
        for client in stale:
            client_props = [p for p in proposals if p.get("lead_name") == client.get("name")]
            contract_val = max((p.get("price", 0) for p in client_props), default=0)
            upsells.append({
                "client_name": client.get("name", ""),
                "company": client.get("company", ""),
                "current_contract_value": contract_val,
                "suggested_upsell": f"Follow-up engagement — {client.get('industry', 'tech')} expansion",
                "estimated_additional_revenue": round(contract_val * 0.6, 0),
                "confidence": round(0.5 + (0.3 if client.get("days_since_contact", 0) < 100 else 0.1), 2),
                "reasoning": f"Last contact {client.get('days_since_contact', '?')} days ago. Previous project completed.",
            })

        upsell_total = sum(u["estimated_additional_revenue"] for u in upsells)

        # ── Insights (reference the actual lead) ──
        new_lead_name = new_inv.get("lead_name", "New lead") if new_inv else "New lead"
        new_lead_company = new_inv.get("lead_company", "") if new_inv else ""
        insights = [
            f"New deal: ${new_deal_amount:,.0f} invoice sent to {new_lead_name}"
            + (f" at {new_lead_company}" if new_lead_company else ""),
            f"Total paid revenue: ${total_revenue:,.0f} across {len(paid)} invoices",
            f"{len(outstanding_list)} outstanding invoice{'s' if len(outstanding_list) != 1 else ''} "
            f"totaling ${total_outstanding:,.0f}",
            f"Close rate: {close_rate * 100:.0f}% ({accepted} accepted / {total_props} proposals)",
            f"Average deal size: ${avg_deal:,.0f}",
            f"{len(upsells)} upsell candidate{'s' if len(upsells) != 1 else ''} — "
            f"${upsell_total:,.0f} potential revenue",
            f"Forecast: ${forecast[0]['predicted_revenue']:,.0f}/mo next month, growing ~8% MoM",
        ]

        return {
            "total_revenue": round(total_revenue, 2),
            "outstanding_invoices": round(total_outstanding, 2),
            "outstanding_count": len(outstanding_list),
            "monthly_recurring": round(mrr, 2),
            "avg_deal_size": round(avg_deal, 2),
            "close_rate": close_rate,
            "forecast": forecast,
            "upsell_opportunities": upsells,
            "insights": insights,
        }

    def _run():
        try:
            shared["crew_running"] = True
            shared["agent_logs"] = []
            shared["timeline_events"] = []
            shared["crew_result"] = None
            shared["error"] = None
            shared["pipeline_status"] = {
                "research": "idle", "proposal": "idle",
                "invoice": "idle", "analysis": "idle",
            }
            shared["agent_activity"] = {
                "research": {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
                "proposal": {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
                "invoice":  {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
                "analysis": {"status": "idle", "action": "", "sub_tasks": [], "progress": 0.0},
            }

            _add_log("SoloForge", f"Starting pipeline for: {lead_input[:80]}...")
            _add_timeline("research", f"Pipeline started for: {lead_input[:50]}", "🔥")

            # --- Option A: Simulated activity (demo mode, USE_MOCK_TOOLS=true) ---
            # We run simulated sub-task animations, then kick off CrewAI.
            # In a real deployment, CrewAI callbacks would drive these updates.

            from soloforge.config.settings import settings

            if settings.use_mock_tools:
                # Simulate all 4 stages with animated sub-tasks
                for stage in ["research", "proposal", "invoice", "analysis"]:
                    _simulate_stage(stage, lead_input)

                # Now run the actual crew (will be fast with mocks)
                _add_log("SoloForge", "Running CrewAI pipeline...")
                from soloforge.crew.soloforge_crew import SoloForgeCrew
                forge = SoloForgeCrew(lead_input)
                result = forge.kickoff()
            else:
                # Real mode: run CrewAI directly with task callbacks for
                # progressive UI updates as each stage completes.
                _add_log("SoloForge", "Initializing agents with real APIs...")
                from soloforge.crew.soloforge_crew import SoloForgeCrew
                forge = SoloForgeCrew(lead_input)

                _real_stages = ["research", "proposal", "invoice", "analysis"]
                _real_stage_idx = [0]  # mutable counter in list for closure

                # Start first stage as running
                shared["pipeline_status"]["research"] = "running"
                _update_activity("research", "Processing with real APIs...", 0, 0.25, "running")
                _add_timeline("research", "Starting research phase", "🚀", "running")

                def _on_task_complete(task_output):
                    """Called by CrewAI after each task finishes."""
                    idx = _real_stage_idx[0]
                    if idx >= len(_real_stages):
                        return
                    stage = _real_stages[idx]
                    agent_name = STAGE_AGENT_NAMES[stage]

                    # Mark current stage complete
                    shared["pipeline_status"][stage] = "complete"
                    _update_activity(stage, "Complete!", 4, 1.0, "complete")
                    _add_log(agent_name, f"{stage.title()} phase complete!")
                    _add_timeline(stage, f"{stage.title()} complete ✓", "✅", "complete")

                    # Store task output progressively
                    shared["task_outputs"][stage] = _extract_task_data(task_output)

                    # Advance to next stage
                    _real_stage_idx[0] = idx + 1
                    next_idx = idx + 1
                    if next_idx < len(_real_stages):
                        next_stage = _real_stages[next_idx]
                        shared["pipeline_status"][next_stage] = "running"
                        _update_activity(next_stage, "Processing with real APIs...", 0, 0.25, "running")
                        _add_log(STAGE_AGENT_NAMES[next_stage], f"Starting {next_stage} phase...")
                        _add_timeline(next_stage, f"Starting {next_stage} phase", "🚀", "running")

                result = forge.kickoff(task_callback=_on_task_complete)

                # Safety net: ensure all stages are marked complete
                for stage in _real_stages:
                    if shared["pipeline_status"].get(stage) != "complete":
                        shared["pipeline_status"][stage] = "complete"
                        _update_activity(stage, "Complete!", 4, 1.0, "complete")

            # ── Store final results (both mock and real modes) ──────────

            # crew_result: always store as a plain dict for UI consumption
            if hasattr(result, "pydantic") and result.pydantic:
                shared["crew_result"] = (
                    result.pydantic.model_dump()
                    if hasattr(result.pydantic, "model_dump")
                    else result.pydantic
                )
            elif hasattr(result, "raw"):
                shared["crew_result"] = _try_parse_raw(result.raw)
            else:
                shared["crew_result"] = {"raw": str(result)}

            # task_outputs: store as dicts (may already be set by callback)
            if hasattr(result, "tasks_output"):
                task_names = ["research", "proposal", "invoice", "analysis"]
                for i, task_output in enumerate(result.tasks_output):
                    if i < len(task_names):
                        name = task_names[i]
                        # Only overwrite if not already set by callback
                        if name not in shared["task_outputs"] or not isinstance(shared["task_outputs"].get(name), dict):
                            shared["task_outputs"][name] = _extract_task_data(task_output)

            _add_log("SoloForge", "Pipeline complete! All stages finished. 🎉")
            _add_timeline("analysis", "Pipeline complete! 🎉", "🏁", "complete")

            shared["run_history"].append({
                "lead": lead_input[:50],
                "status": "complete",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

        except Exception as e:
            _add_log("SoloForge", f"Pipeline error: {str(e)}")
            shared["error"] = str(e)
            shared["run_history"].append({
                "lead": lead_input[:50],
                "status": "error",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            for key, val in shared["pipeline_status"].items():
                if val == "running":
                    shared["pipeline_status"][key] = "error"
                    shared["agent_activity"][key]["status"] = "error"
                    shared["agent_activity"][key]["action"] = f"Error: {str(e)[:60]}"

        finally:
            shared["crew_running"] = False

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()


# ─── Inject Global Theme ─────────────────────────────────────────────
from soloforge.dashboard.components.theme import inject_global_css, C
inject_global_css()

# ─── Render Layout ───────────────────────────────────────────────────
# Layout: Sidebar (Streamlit default) | Main Content (~70%) | Activity Feed (~30%)

# Sidebar
lead_input, run_clicked = render_sidebar()

# Header — gradient brand (spans full width above the two-column split)
st.markdown(
    f"""
    <div style="text-align:center;padding:0 0 6px 0;">
        <div style="display:flex;align-items:center;justify-content:center;gap:10px;">
            <span style="font-size:1.6rem;">🔥</span>
            <h1 style="
                margin:0;font-size:1.5rem;font-weight:800;letter-spacing:-0.03em;
                background:linear-gradient(135deg, #8B5CF6, #EC4899);
                -webkit-background-clip:text;
                -webkit-text-fill-color:transparent;
                background-clip:text;
            ">SoloForge</h1>
        </div>
        <p style="color:{C.TEXT_MUTED};margin:2px 0 0 0;font-size:0.72rem;
                  letter-spacing:0.02em;">
            Autonomous COO for Solopreneurs — Turn leads into revenue while you build
        </p>
        <div style="
            height:1px;max-width:120px;margin:6px auto 0 auto;
            background:linear-gradient(90deg, transparent, #8B5CF6, #EC4899, transparent);
            border-radius:1px;
        "></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ─── Two-column split: Main Content | Activity Feed ──────────────────
main_col, feed_col = st.columns([7, 3], gap="medium")

with main_col:
    # Agent Activity Cards (with dynamic highlighting + output expanders + flow lines)
    render_agent_cards(_shared["agent_activity"], _shared["task_outputs"])

    # Gradient spacer
    st.markdown(
        f'<div style="height:1px;background:linear-gradient(90deg,transparent,{C.BORDER},transparent);'
        f'margin:14px 0;"></div>',
        unsafe_allow_html=True,
    )

    # KPI Cards (progressive — updates as stages complete)
    render_kpis(_shared["crew_result"], _shared["task_outputs"])

    st.markdown(
        f'<div style="height:1px;background:linear-gradient(90deg,transparent,{C.BORDER},transparent);'
        f'margin:14px 0;"></div>',
        unsafe_allow_html=True,
    )

    # Chart + Upsells side by side (within the main column)
    chart_col, upsell_col = st.columns([3, 2])
    with chart_col:
        render_forecast_chart(_shared["crew_result"], _shared["task_outputs"])
    with upsell_col:
        render_upsell_table(_shared["crew_result"], _shared["task_outputs"])

    st.markdown(
        f'<div style="height:1px;background:linear-gradient(90deg,transparent,{C.BORDER},transparent);'
        f'margin:14px 0;"></div>',
        unsafe_allow_html=True,
    )

    # Insights
    render_insights(_shared["crew_result"], _shared["task_outputs"])

    # Approval Modal (shown when invoice needs approval)
    if st.session_state.approval_pending and st.session_state.pending_invoice:
        st.markdown(
            f'<div style="height:1px;background:linear-gradient(90deg,transparent,{C.BORDER},transparent);'
            f'margin:14px 0;"></div>',
            unsafe_allow_html=True,
        )
        render_approval_modal(st.session_state.pending_invoice)

with feed_col:
    # Activity Feed — right-side panel (timeline + logs combined)
    render_activity_feed(
        _shared["timeline_events"],
        _shared["agent_logs"],
        is_running=_shared["crew_running"],
    )

# Show error banner if pipeline failed (full width, below both columns)
if _shared.get("error"):
    st.error(f"Pipeline error: {_shared['error']}")

# ─── Handle Run Button ──────────────────────────────────────────────

if run_clicked and lead_input and not _shared["crew_running"]:
    run_crew_in_background(lead_input)
    st.rerun()

# Auto-refresh while crew is running
if _shared["crew_running"]:
    time.sleep(2)
    st.rerun()

# ─── Footer ─────────────────────────────────────────────────────────

st.markdown(
    f"""
    <div style="text-align:center;padding:24px 0 12px 0;">
        <div style="
            height:1px;max-width:120px;margin:0 auto 16px auto;
            background:linear-gradient(90deg, transparent, #8B5CF6, #EC4899, transparent);
        "></div>
        <div style="color:{C.TEXT_DIM};font-size:0.7rem;letter-spacing:0.06em;">
            Built with CrewAI &middot; Composio &middot; Snowflake Cortex &middot; Skyfire
        </div>
        <div style="color:{C.TEXT_DIM};font-size:0.65rem;margin-top:4px;letter-spacing:0.04em;">
            SoloForge — The first truly autonomous COO for the solo-founder era
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
