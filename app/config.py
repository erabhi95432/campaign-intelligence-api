from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://campaigns:campaigns@localhost:5432/campaigns"
    api_key: str = ""
    xai_api_key: str = ""
    xai_model: str = "grok-3-mini"
    xai_base_url: str = "https://api.x.ai/v1"
    xai_timeout_seconds: float = Field(default=30, gt=0, le=120)
    xai_max_attempts: int = Field(default=2, ge=1, le=5)
    log_level: str = "INFO"

    @model_validator(mode="after")
    def require_production_secrets(self) -> "Settings":
        if self.app_env.lower() == "production" and (not self.api_key or not self.xai_api_key):
            raise ValueError("API_KEY and XAI_API_KEY must be configured in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
