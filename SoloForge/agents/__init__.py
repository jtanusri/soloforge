"""Agent definitions and shared LLM configuration."""

from crewai import LLM
from soloforge.config.settings import settings


def get_llm() -> LLM:
    """Return the shared LLM instance for all agents."""
    return LLM(
        model=settings.llm_model,
        api_key=settings.anthropic_api_key,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )
