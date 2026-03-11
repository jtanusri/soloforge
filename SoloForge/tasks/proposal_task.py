"""Proposal Task — Crafts personalized proposal from LeadDossier."""

from crewai import Task, Agent
from soloforge.contracts.proposal import Proposal


def create_proposal_task(agent: Agent, research_task: Task) -> Task:
    """Create the proposal writing task.

    Args:
        agent: The Proposal Writer agent
        research_task: The completed research task (provides context)
    """
    return Task(
        description=(
            "Using the LeadDossier from the research phase, create a highly personalized "
            "proposal for this lead.\n\n"
            "YOUR DELIVERABLES:\n\n"
            "1. SUBJECT LINE: Write a compelling, non-generic email subject that references "
            "something specific about the lead or their company. No 'Quick question' or "
            "'Partnership opportunity' — make it personal.\n\n"
            "2. EMAIL BODY: Write a full proposal email (3-5 paragraphs) that:\n"
            "   - Opens with a hook referencing their specific situation, recent news, or pain point\n"
            "   - Demonstrates understanding of their industry challenges\n"
            "   - Proposes a clear solution with specific deliverables\n"
            "   - Includes social proof or relevant experience\n"
            "   - Presents pricing with clear ROI justification\n"
            "   - Ends with a clear, low-friction CTA (suggest a 15-min call)\n\n"
            "3. PRICING: Set a realistic price based on:\n"
            "   - Company size: Startup (<50): $2K-$8K, Mid-market: $8K-$25K, Enterprise: $25K+\n"
            "   - Industry: Tech=higher, Nonprofit=lower\n"
            "   - If confidence_score < 0.5: use wider range, softer language\n\n"
            "4. DELIVERABLES: List 3-5 specific deliverables\n\n"
            "5. TIMELINE: Estimate in weeks (typically 2-8 weeks)\n\n"
            "6. SAVE: Save the complete proposal to Snowflake using the save_proposal tool.\n"
            "   Provide: lead_name, company, subject, body, price, scope_summary\n\n"
            "7. Output a complete Proposal object. Set email_sent to false — sending happens later."
        ),
        expected_output=(
            "A Proposal with: personalized subject line, full email body in markdown, "
            "realistic price (float), scope_summary (one paragraph), deliverables (list), "
            "timeline_weeks (int), proposal_id (set to the proposal_id from Snowflake save), "
            "and email_sent=false."
        ),
        agent=agent,
        context=[research_task],
        output_pydantic=Proposal,
    )
