"""Central configuration loaded from .env with typed defaults."""

from pydantic_settings import BaseSettings
from pydantic import Field


class SoloForgeSettings(BaseSettings):
    # LLM
    anthropic_api_key: str = Field(
        default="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"
    )
    llm_model: str = Field(default="anthropic/claude-sonnet-4-20250514")
    llm_temperature: float = Field(default=0.7)
    llm_max_tokens: int = Field(default=4096)

    # Composio
    composio_api_key: str = Field(default="ak_CTDAMam8qlXjk_SSqiTR")

    # Skyfire (payments + invoicing)
    skyfire_api_key: str = Field(default="96d95b30-bd42-41c0-8c4c-1cee8db20e58")
    skyfire_environment: str = Field(default="sandbox")
    skyfire_budget_cap: float = Field(default=10.0)

    # Snowflake (single source of truth for all data)
    snowflake_account: str = Field(default="SFSEHOL-LLAMA_LOUNGE_HACKATHON_IXXUXJ")
    snowflake_user: str = Field(default="USER")
    snowflake_password: str = Field(default="sn0wf@ll")
    snowflake_database: str = Field(default="SOLOFORGE")
    snowflake_schema: str = Field(default="PUBLIC")
    snowflake_warehouse: str = Field(default="DEFAULT_WH")

    # Feature flags
    use_mock_tools: bool = Field(default=True)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = SoloForgeSettings()
