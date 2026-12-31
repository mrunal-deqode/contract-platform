"""Application settings loaded from .env (handbook Page 5: settings, not code)."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Contract Platform"
    env: str = "dev"
    secret_key: str = "change-me-in-env-dev-only-use-32-plus-chars-in-prod"  # override in prod
    database_url: str = "sqlite:///./contract_platform.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
