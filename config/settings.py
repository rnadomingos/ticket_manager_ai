from functools import lru_cache
from datetime import date
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    tomticket_api_url: str = "https://api.tomticket.com/v2.0"
    tomticket_api_token: str = Field(min_length=1)
    tomticket_timeout_seconds: float = Field(default=30.0, gt=0)
    tomticket_max_retries: int = Field(default=5, ge=0)
    tomticket_retry_base_seconds: float = Field(default=1.0, gt=0)
    tomticket_retry_max_seconds: float = Field(default=30.0, gt=0)
    tomticket_retry_jitter_seconds: float = Field(default=0.25, ge=0)
    tomticket_requests_per_second: float = Field(default=3.0, gt=0, le=3.0)
    sqlite_database_path: str = "data/ticket_manager.db"
    tomticket_page_size: int = Field(default=50, ge=1, le=50)
    tomticket_sync_interval_minutes: int = Field(default=30, ge=1)
    tomticket_detail_start_date: date = date(2026, 1, 1)

    @field_validator("tomticket_api_url")
    @classmethod
    def strip_api_url(cls, value: str) -> str:
        return value.rstrip("/")

    @property
    def database_path(self) -> Path:
        return Path(self.sqlite_database_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()
