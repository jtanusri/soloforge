"""Integration tests for crew assembly and execution.

NOTE: test_full_pipeline requires ANTHROPIC_API_KEY and actually calls the LLM.
Mark with @pytest.mark.integration and skip if no key is available.
"""

import pytest
import os


class TestCrewAssembly:
    """Tests that don't require an API key — just verify assembly."""

    def test_agents_create_successfully(self):
        """Verify all 4 agents can be instantiated."""
        from soloforge.agents.lead_researcher import create_lead_researcher
        from soloforge.agents.proposal_writer import create_proposal_writer
        from soloforge.agents.invoicer import create_invoicer
        from soloforge.agents.revenue_analyst import create_revenue_analyst

        researcher = create_lead_researcher()
        assert researcher.role == "Lead Research Analyst"
        assert len(researcher.tools) == 3

        writer = create_proposal_writer()
        assert "Proposal Writer" in writer.role
        assert len(writer.tools) == 1

        invoicer = create_invoicer()
        assert "Invoice Manager" in invoicer.role
        assert len(invoicer.tools) == 5

        analyst = create_revenue_analyst()
        assert "Revenue Analyst" in analyst.role
        assert len(analyst.tools) == 3

    def test_crew_builds_without_error(self):
        """Verify the crew can be assembled (not executed)."""
        from soloforge.crew.soloforge_crew import SoloForgeCrew

        forge = SoloForgeCrew("Test lead input")
        crew = forge.build()

        assert len(crew.agents) == 4
        assert len(crew.tasks) == 4
        assert crew.process.value == "sequential"

    def test_task_chain_has_correct_context(self):
        """Verify tasks are chained via context correctly."""
        from soloforge.crew.soloforge_crew import SoloForgeCrew

        forge = SoloForgeCrew("Test lead")

        # Proposal task should have research as context
        assert forge.research_task in forge.proposal_task.context

        # Invoice task should have proposal as context
        assert forge.proposal_task in forge.invoice_task.context

        # Analysis task should have invoice as context
        assert forge.invoice_task in forge.analysis_task.context

    def test_invoice_task_has_human_input(self):
        """Verify the invoice task human_input matches mock-tools setting.

        In mock/demo mode (USE_MOCK_TOOLS=true, the test default),
        human_input is disabled (auto-approve).  In real mode it is enabled.
        """
        from soloforge.crew.soloforge_crew import SoloForgeCrew
        from soloforge.config.settings import settings

        forge = SoloForgeCrew("Test lead")
        if settings.use_mock_tools:
            assert forge.invoice_task.human_input is False
        else:
            assert forge.invoice_task.human_input is True

    def test_other_tasks_no_human_input(self):
        """Verify non-invoice tasks don't require human input."""
        from soloforge.crew.soloforge_crew import SoloForgeCrew

        forge = SoloForgeCrew("Test lead")
        assert forge.research_task.human_input is False
        assert forge.proposal_task.human_input is False
        assert forge.analysis_task.human_input is False


@pytest.mark.integration
class TestFullPipeline:
    """Full end-to-end tests that require ANTHROPIC_API_KEY."""

    @pytest.fixture(autouse=True)
    def skip_if_no_key(self):
        if not os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY") == "sk-ant-test-key":
            pytest.skip("ANTHROPIC_API_KEY not set — skipping integration test")

    def test_full_pipeline_with_mocks(self):
        """Run the full crew pipeline with mock tools."""
        from soloforge.crew.soloforge_crew import SoloForgeCrew

        forge = SoloForgeCrew(
            "Jane Smith, VP of Engineering at TechNova Inc. - jane.smith@technova.io"
        )
        result = forge.kickoff()

        # Verify we got a result
        assert result is not None
        assert hasattr(result, "raw")
        assert len(result.raw) > 0

        # Verify task outputs
        if hasattr(result, "tasks_output"):
            assert len(result.tasks_output) == 4
