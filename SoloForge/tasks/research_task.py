"""Research Task — Produces a LeadDossier from raw user input."""

from crewai import Task, Agent
from soloforge.contracts.lead_dossier import LeadDossier


def create_research_task(agent: Agent, lead_input: str) -> Task:
    """Create the lead research task.

    Args:
        agent: The Lead Researcher agent
        lead_input: Raw user input (email, LinkedIn URL, or prompt)
    """
    return Task(
        description=(
            f"Research the following lead thoroughly:\n\n"
            f"INPUT: {lead_input}\n\n"
            "Your research process:\n"
            "1. Use linkedin_search to find their professional profile, role, headline, "
            "   company, and recent activity. If the input is an email, extract the name first.\n"
            "2. Use web_search to find company news, funding rounds, product launches, "
            "   hiring activity, and industry trends. Search for both the person and company.\n"
            "3. Use gmail_search to check for any prior email correspondence with this contact.\n"
            "4. Synthesize all findings into a comprehensive LeadDossier.\n\n"
            "IMPORTANT:\n"
            "- Populate ALL fields in the LeadDossier schema\n"
            "- Identify at least 2-3 specific pain points (not generic ones)\n"
            "- Include recent activity (posts, news, job changes)\n"
            "- List what data sources you used in the data_sources field\n"
            "- Set confidence_score based on data quality:\n"
            "  - 0.8-1.0: Rich LinkedIn + web data + email history\n"
            "  - 0.5-0.7: Partial LinkedIn + web data, no email history\n"
            "  - 0.2-0.4: Web-only, minimal LinkedIn, guessed fields\n"
            f"- Set raw_input to: {lead_input}"
        ),
        expected_output=(
            "A complete LeadDossier JSON with all fields populated. "
            "Pain points must be specific and actionable, not generic. "
            "The confidence_score must accurately reflect data quality."
        ),
        agent=agent,
        output_pydantic=LeadDossier,
    )
