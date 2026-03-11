"""SoloForge Crew — Orchestrates the full 4-agent sequential pipeline.

Flow: Lead Input → Research → Proposal → Invoice (human approval) → Analysis → Dashboard
"""

import os
from crewai import Crew, Process
from crewai.memory import Memory

from soloforge.config.settings import settings
from soloforge.agents.lead_researcher import create_lead_researcher
from soloforge.agents.proposal_writer import create_proposal_writer
from soloforge.agents.invoicer import create_invoicer
from soloforge.agents.revenue_analyst import create_revenue_analyst
from soloforge.tasks.research_task import create_research_task
from soloforge.tasks.proposal_task import create_proposal_task
from soloforge.tasks.invoice_task import create_invoice_task
from soloforge.tasks.analysis_task import create_analysis_task

# ─── Ensure API keys are in os.environ for litellm/CrewAI internals ──
# pydantic-settings reads from .env into its own fields but does NOT
# export them to os.environ.  CrewAI's Memory system calls litellm
# which reads ANTHROPIC_API_KEY directly from os.environ.  Without this
# bridge, litellm falls back to looking for OPENAI_API_KEY and fails.
if settings.anthropic_api_key and not os.environ.get("ANTHROPIC_API_KEY"):
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key


class SoloForgeCrew:
    """Assembles and runs the full SoloForge 4-agent pipeline.

    Usage:
        forge = SoloForgeCrew("Jane Smith, VP Eng at TechNova - jane@technova.io")
        result = forge.kickoff()
        # result.pydantic is a RevenueSnapshot
    """

    def __init__(self, lead_input: str):
        """Initialize the crew with a lead input.

        Args:
            lead_input: Raw user input — email, LinkedIn URL, name + company,
                       or a prompt like "Chase upsell with past client X"
        """
        self.lead_input = lead_input

        # Create agents
        self.researcher = create_lead_researcher()
        self.writer = create_proposal_writer()
        self.invoicer = create_invoicer()
        self.analyst = create_revenue_analyst()

        # Create tasks (chained via context)
        self.research_task = create_research_task(
            self.researcher, lead_input
        )
        self.proposal_task = create_proposal_task(
            self.writer, self.research_task
        )
        self.invoice_task = create_invoice_task(
            self.invoicer, self.proposal_task,
            auto_approve=settings.use_mock_tools,
        )
        self.analysis_task = create_analysis_task(
            self.analyst, self.invoice_task
        )

    def build(self, task_callback=None, step_callback=None) -> Crew:
        """Build the Crew object (without executing).

        Args:
            task_callback: Optional callback invoked after each task completes.
                          Receives a TaskOutput object.
            step_callback: Optional callback invoked after each agent step.
        """
        # Configure memory to use Anthropic (Claude) instead of defaulting to
        # OpenAI's gpt-4o-mini.  We use the local SentenceTransformer for
        # embeddings so no extra API key is required for that part.
        crew_memory = Memory(
            llm="anthropic/claude-3-haiku-20240307",
            embedder={
                "provider": "sentence-transformer",
                "config": {
                    "model_name": "all-MiniLM-L6-v2",
                    "device": "cpu",
                },
            },
        )

        kwargs = dict(
            agents=[
                self.researcher,
                self.writer,
                self.invoicer,
                self.analyst,
            ],
            tasks=[
                self.research_task,
                self.proposal_task,
                self.invoice_task,
                self.analysis_task,
            ],
            process=Process.sequential,
            memory=crew_memory,
            verbose=True,
        )
        if task_callback is not None:
            kwargs["task_callback"] = task_callback
        if step_callback is not None:
            kwargs["step_callback"] = step_callback

        return Crew(**kwargs)

    def kickoff(self, task_callback=None, step_callback=None):
        """Build and execute the full pipeline.

        Args:
            task_callback: Optional callback invoked after each task completes.
            step_callback: Optional callback invoked after each agent step.

        Returns:
            CrewOutput — access .pydantic for RevenueSnapshot,
                         .raw for raw text, .tasks_output for per-task results
        """
        crew = self.build(task_callback=task_callback, step_callback=step_callback)
        result = crew.kickoff()
        return result


def run_soloforge(lead_input: str):
    """Convenience function to run the full pipeline.

    Args:
        lead_input: Raw user input (email, URL, or prompt)

    Returns:
        CrewOutput with the final RevenueSnapshot
    """
    forge = SoloForgeCrew(lead_input)
    return forge.kickoff()


# ─── CLI entry point for testing ─────────────────────────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        lead = " ".join(sys.argv[1:])
    else:
        lead = "Jane Smith, VP of Engineering at TechNova Inc. - jane.smith@technova.io"

    print(f"\n{'='*60}")
    print(f"  SoloForge — Autonomous Revenue Pipeline")
    print(f"  Lead Input: {lead}")
    print(f"{'='*60}\n")

    result = run_soloforge(lead)

    print(f"\n{'='*60}")
    print(f"  PIPELINE COMPLETE")
    print(f"{'='*60}")
    print(f"\nFinal Output:\n{result.raw}")

    if hasattr(result, "pydantic") and result.pydantic:
        print(f"\nStructured RevenueSnapshot:")
        print(result.pydantic.model_dump_json(indent=2))
