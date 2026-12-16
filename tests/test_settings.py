from config.settings import Settings
from datetime import date


def test_settings_defaults_and_limits(monkeypatch):
    monkeypatch.delenv("TOMTICKET_REQUESTS_PER_SECOND", raising=False)
    settings = Settings(
        _env_file=None,
        tomticket_api_token="secret",
        sqlite_database_path="data/test.db",
    )
    assert settings.tomticket_page_size == 50
    assert settings.tomticket_sync_interval_minutes == 30
    assert settings.tomticket_max_retries == 5
    assert settings.tomticket_retry_base_seconds == 1.0
    assert settings.tomticket_retry_max_seconds == 30.0
    assert settings.tomticket_retry_jitter_seconds == 0.25
    assert settings.tomticket_requests_per_second == 3.0
    assert settings.database_path.name == "test.db"
    assert settings.tomticket_detail_start_date == date(2026, 1, 1)


def test_settings_reject_rate_above_documented_limit():
    from pydantic import ValidationError
    import pytest

    with pytest.raises(ValidationError):
        Settings(tomticket_api_token="secret", tomticket_requests_per_second=3.1)
