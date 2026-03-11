"""Analysis Task — Revenue analytics, forecasting, and upsell detection."""

from crewai import Task, Agent
from soloforge.contracts.revenue_snapshot import RevenueSnapshot


def create_analysis_task(agent: Agent, invoice_task: Task) -> Task:
    """Create the revenue analysis task.

    Args:
        agent: The Revenue Analyst agent
        invoice_task: The completed invoice task (provides context)
    """
    return Task(
        description=(
            "Using the InvoiceRecord from the invoicing phase, perform comprehensive "
            "revenue analysis and produce a dashboard-ready RevenueSnapshot.\n\n"
            "STEP-BY-STEP PROCESS:\n\n"
            "1. STORE DATA:\n"
            "   - Use snowflake_write to store the new invoice in the 'invoices' table\n"
            "   - Pass the invoice data as a JSON string with fields: lead_name, "
            "     company, amount, status, created_at\n\n"
            "2. QUERY REVENUE METRICS:\n"
            "   - Use snowflake_read with query 'total revenue from all invoices' to get "
            "     aggregate metrics (total_revenue, outstanding, paid counts)\n"
            "   - Also query 'monthly revenue breakdown' for trend data\n\n"
            "3. FORECAST:\n"
            "   - Use snowflake_forecast with months_ahead=6 to get predicted revenue "
            "     with confidence intervals for the next 6 months\n\n"
            "4. UPSELL OPPORTUNITIES:\n"
            "   - Use snowflake_read with query 'stale clients not contacted in 60 days' "
            "     to find upsell candidates\n"
            "   - For each candidate, assess: current_contract_value, what to upsell, "
            "     estimated additional revenue, confidence, and reasoning\n\n"
            "5. INSIGHTS:\n"
            "   - Generate 3-5 key insights (e.g., 'Revenue growing 8% monthly', "
            "     'Collection rate is 80%', 'Client X is due for re-engagement')\n\n"
            "6. OUTPUT:\n"
            "   - Compile into a RevenueSnapshot with: total_revenue, outstanding_invoices, "
            "     outstanding_count, monthly_recurring, avg_deal_size, close_rate, "
            "     forecast (list of ForecastPoints), upsell_opportunities, and insights"
        ),
        expected_output=(
            "A RevenueSnapshot with all metrics populated: total_revenue (float), "
            "outstanding_invoices (float), outstanding_count (int), monthly_recurring (float), "
            "avg_deal_size (float), close_rate (float 0-1), forecast (list with 6 months of "
            "ForecastPoint objects), upsell_opportunities (list), and insights (list of strings)."
        ),
        agent=agent,
        context=[invoice_task],
        output_pydantic=RevenueSnapshot,
    )
