from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # ignore other envs from root .env
    )
    MASTER_AGENT_API_KEY: str = Field(
        alias="MASTER_AGENT_API_KEY",
        description="Agent API key for master server communication. Must be set via MASTER_AGENT_API_KEY env var.",
    )
    MASTER_BE_API_KEY: str = Field(
        alias="MASTER_BE_API_KEY",
        description="Backend API key for master server communication. Must be set via MASTER_BE_API_KEY env var.",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Get the settings object.

    Returns:
        Settings: The settings object.
    """
    return Settings()
