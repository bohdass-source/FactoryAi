from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "development-only-factoryai-secret-change-me-32-bytes"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://factoryai:factoryai@localhost:5432/factoryai"
    jwt_secret: str = DEFAULT_JWT_SECRET
    ai_provider: Literal["external", "demo"] = "external"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    n8n_webhook_url: str = ""
    n8n_webhook_timeout_seconds: float = 5.0
    cors_origins: str = "http://localhost:3000"
    environment: str = "development"
    rag_top_k: int = 5
    rag_relevance_threshold: float = 0.0
    rag_max_context_chars: int = 12000
    assistant_history_messages: int = 10

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.environment.lower() != "production":
            return self
        if self.ai_provider == "demo":
            raise ValueError("Production cannot use the demo AI provider")
        if self.jwt_secret == DEFAULT_JWT_SECRET or len(self.jwt_secret) < 32:
            raise ValueError("Production requires an explicit JWT_SECRET of at least 32 characters")
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        if not origins or "*" in origins:
            raise ValueError("Production requires explicit CORS_ORIGINS")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
