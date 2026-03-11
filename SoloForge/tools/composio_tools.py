"""Composio-backed tools: LinkedIn search, Gmail search, Web search.

Each tool has mock and real implementations. Mock returns realistic fake data.
Real uses Composio's integration layer.
"""

import json
import uuid
from typing import Type
from pydantic import BaseModel, Field
from soloforge.tools.base import SoloForgeTool


# ─── LinkedIn Search Tool ───────────────────────────────────────────


class LinkedInSearchInput(BaseModel):
    query: str = Field(description="Person name and/or company to search on LinkedIn")


class LinkedInSearchTool(SoloForgeTool):
    name: str = "linkedin_search"
    description: str = (
        "Search LinkedIn for professional profile information about a lead. "
        "Input a person's name, company, or LinkedIn URL. "
        "Returns profile data including role, headline, company, and recent activity."
    )
    args_schema: Type[BaseModel] = LinkedInSearchInput

    def _run_mock(self, **kwargs) -> str:
        query = kwargs.get("query", "Unknown Person")
        # Generate realistic mock profile based on query
        name_parts = query.split()
        first_name = name_parts[0] if name_parts else "Alex"
        last_name = name_parts[1] if len(name_parts) > 1 else "Johnson"

        profile = {
            "name": f"{first_name} {last_name}",
            "headline": "VP of Engineering | Building scalable B2B platforms",
            "company": "TechNova Inc.",
            "location": "San Francisco Bay Area",
            "industry": "B2B SaaS",
            "connections": 2847,
            "about": (
                f"{first_name} is a seasoned engineering leader with 12+ years "
                "of experience building and scaling B2B platforms. Previously at "
                "Stripe, Datadog, and two YC-backed startups."
            ),
            "recent_posts": [
                "Excited to announce our Series B! $25M to transform developer tooling.",
                "Hot take: Most CI/CD pipelines are 10x slower than they need to be.",
                "Hiring senior backend engineers - DM me if interested!",
            ],
            "experience": [
                {"role": "VP of Engineering", "company": "TechNova Inc.", "years": "2022-present"},
                {"role": "Engineering Manager", "company": "Stripe", "years": "2019-2022"},
                {"role": "Senior Engineer", "company": "Datadog", "years": "2016-2019"},
            ],
            "skills": ["Python", "Kubernetes", "System Design", "Team Leadership"],
            "profile_url": f"https://linkedin.com/in/{first_name.lower()}{last_name.lower()}",
            "source": "linkedin_mock",
        }
        return json.dumps(profile, indent=2)

    def _run_real(self, **kwargs) -> str:
        query = kwargs.get("query", "")
        try:
            from composio import Composio
            from soloforge.config.settings import settings

            client = Composio(api_key=settings.composio_api_key)
            result = client.execute_action(
                action="LINKEDIN_SEARCH_PEOPLE",
                params={"query": query},
            )
            return json.dumps(result, indent=2)
        except Exception as e:
            # Fallback to mock on error
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: LinkedIn API error: {str(e)}]'


# ─── Gmail Search Tool ──────────────────────────────────────────────


class GmailSearchInput(BaseModel):
    query: str = Field(description="Email address or name to search in Gmail")


class GmailSearchTool(SoloForgeTool):
    name: str = "gmail_search"
    description: str = (
        "Search Gmail for previous email threads with a contact. "
        "Input an email address or person's name. "
        "Returns matching email threads with subjects, dates, and snippets."
    )
    args_schema: Type[BaseModel] = GmailSearchInput

    def _run_mock(self, **kwargs) -> str:
        query = kwargs.get("query", "contact@example.com")

        # 70% chance of finding prior emails, 30% no history
        import random
        if random.random() < 0.3:
            return json.dumps({
                "threads": [],
                "total_results": 0,
                "message": f"No prior email history found for '{query}'",
                "source": "gmail_mock",
            }, indent=2)

        threads = [
            {
                "subject": "Re: Proposal for Q3 consulting engagement",
                "date": "2025-11-15",
                "snippet": "Thanks for the proposal. We're reviewing internally and will get back next week...",
                "from": query if "@" in query else f"{query.lower().replace(' ', '.')}@company.com",
                "labels": ["INBOX", "IMPORTANT"],
            },
            {
                "subject": "Quick question about your services",
                "date": "2025-09-22",
                "snippet": "Hi, I came across your work on developer tooling. Would love to chat about...",
                "from": query if "@" in query else f"{query.lower().replace(' ', '.')}@company.com",
                "labels": ["INBOX"],
            },
            {
                "subject": "Conference follow-up - SaaStr 2025",
                "date": "2025-08-10",
                "snippet": "Great meeting you at SaaStr! As discussed, I'm looking for help with...",
                "from": query if "@" in query else f"{query.lower().replace(' ', '.')}@company.com",
                "labels": ["INBOX", "STARRED"],
            },
        ]
        return json.dumps({
            "threads": threads,
            "total_results": len(threads),
            "source": "gmail_mock",
        }, indent=2)

    def _run_real(self, **kwargs) -> str:
        query = kwargs.get("query", "")
        try:
            from composio import Composio
            from soloforge.config.settings import settings

            client = Composio(api_key=settings.composio_api_key)
            result = client.execute_action(
                action="GMAIL_SEARCH_EMAILS",
                params={"query": query, "max_results": 5},
            )
            return json.dumps(result, indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Gmail API error: {str(e)}]'


# ─── Web Search Tool ────────────────────────────────────────────────


class WebSearchInput(BaseModel):
    query: str = Field(description="Search query for company news, funding, or industry info")


class WebSearchTool(SoloForgeTool):
    name: str = "web_search"
    description: str = (
        "Search the web for company news, funding rounds, product launches, "
        "hiring activity, and recent developments. Use this as a fallback "
        "when LinkedIn data is limited, or to enrich lead research."
    )
    args_schema: Type[BaseModel] = WebSearchInput

    def _run_mock(self, **kwargs) -> str:
        query = kwargs.get("query", "technology company")

        results = [
            {
                "title": "TechNova Raises $25M Series B to Scale Developer Platform",
                "url": "https://techcrunch.com/2025/10/15/technova-series-b/",
                "snippet": (
                    "TechNova Inc. announced a $25M Series B round led by Accel Partners. "
                    "The company plans to use the funding to expand its engineering team "
                    "and accelerate product development."
                ),
                "date": "2025-10-15",
            },
            {
                "title": "How TechNova is Rethinking CI/CD for Modern Teams",
                "url": "https://devops.com/technova-cicd-innovation/",
                "snippet": (
                    "CEO Maria Chen explains how TechNova's platform reduces build times "
                    "by 70% compared to traditional Jenkins pipelines, attracting clients "
                    "like Stripe and Notion."
                ),
                "date": "2025-09-28",
            },
            {
                "title": "TechNova Hiring Spree: 50 New Roles Posted",
                "url": "https://builtin.com/jobs/technova",
                "snippet": (
                    "The B2B SaaS startup has posted 50 new roles across engineering, "
                    "sales, and customer success, signaling rapid growth post-funding."
                ),
                "date": "2025-11-02",
            },
            {
                "title": "Developer Tool Spending Up 34% YoY, Report Finds",
                "url": "https://venturebeat.com/2025/11/20/devtool-spending-report/",
                "snippet": (
                    "Enterprise spending on developer tools and platforms grew 34% "
                    "year-over-year in 2025, with CI/CD and observability leading growth."
                ),
                "date": "2025-11-20",
            },
        ]
        return json.dumps({
            "results": results,
            "total_results": len(results),
            "query": query,
            "source": "web_search_mock",
        }, indent=2)

    def _run_real(self, **kwargs) -> str:
        query = kwargs.get("query", "")
        try:
            from composio import Composio
            from soloforge.config.settings import settings

            client = Composio(api_key=settings.composio_api_key)
            result = client.execute_action(
                action="SERPAPI_SEARCH",
                params={"query": query, "num_results": 5},
            )
            return json.dumps(result, indent=2)
        except Exception as e:
            return self._run_mock(**kwargs) + f'\n\n[FALLBACK: Web search error: {str(e)}]'


# ─── Factory ────────────────────────────────────────────────────────


def get_composio_tools() -> list:
    """Returns all three Composio-backed research tools."""
    return [LinkedInSearchTool(), GmailSearchTool(), WebSearchTool()]
