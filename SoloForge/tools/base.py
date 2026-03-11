"""Abstract base tool with mock/real dispatch pattern."""

from crewai.tools import BaseTool
from abc import abstractmethod
from soloforge.config.settings import settings


class SoloForgeTool(BaseTool):
    """
    Base class for all SoloForge tools.

    Subclasses implement _run_mock() and _run_real().
    The _run() method dispatches based on settings.use_mock_tools.

    This pattern means:
    - One class per tool (not separate Mock/Real classes)
    - Swapping mock→real is a single .env change (USE_MOCK_TOOLS=false)
    - Agent code never changes regardless of mode
    """

    @abstractmethod
    def _run_mock(self, **kwargs) -> str:
        """Return realistic fake data for demo/testing."""
        ...

    @abstractmethod
    def _run_real(self, **kwargs) -> str:
        """Call the real external API."""
        ...

    def _run(self, **kwargs) -> str:
        if settings.use_mock_tools:
            return self._run_mock(**kwargs)
        return self._run_real(**kwargs)
