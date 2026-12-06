from config.settings import Settings
from datetime import date


def test_settings_defaults_and_limits():
    settings = Settings(tomticket_api_token="secret", sqlite_database_path="data/test.db")
    assert settings.tomticket_page_size == 50
    assert settings.tomticket_sync_interval_minutes == 30
    assert settings.database_path.name == "test.db"
    assert settings.tomticket_detail_start_date == date(2026, 1, 1)
