from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Job Application Assistant"
    environment: str = "development"
    database_url: str = Field(default="postgresql+psycopg://postgres:postgres@postgres:5432/ai_job_assistant")
    redis_url: str = Field(default="redis://redis:6379/0")
    jwt_secret_key: str = Field(default="change-me-in-production")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 45
    local_storage_dir: Path = Path("/app/storage")
    frontend_url: str = "http://localhost:3000"
    free_daily_generation_limit: int = 5
    max_running_generations_per_user: int = 3
    celery_task_time_limit_seconds: int = 180
    celery_worker_concurrency: int = 2
    rate_limit_per_minute: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
