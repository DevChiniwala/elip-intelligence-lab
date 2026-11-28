from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./elip.db"
    demo_mode: bool = True
    llm_provider: str = "demo"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    llm_timeout_seconds: float = 12
    tenant_tokens: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    preview_ttl_seconds: int = 1800
    rate_limit_per_minute: int = 120


@lru_cache
def settings() -> Settings:
    return Settings()
