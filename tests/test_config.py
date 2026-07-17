"""Tests for configuration."""
from __future__ import annotations

import pytest

from autobot_report.config import Config


@pytest.mark.usefixtures("env")
def test_config_loads_required_token():
    config = Config()
    assert config.discord_bot_token == "test-token"
    assert config.openweathermap_api_key == "test-weather-key"
    assert config.news_api_key == "test-news-key"
    assert config.openai_api_key is None


def test_config_missing_token_raises():
    config = Config({})
    with pytest.raises(RuntimeError, match="DISCORD_BOT_TOKEN"):
        _ = config.discord_bot_token


@pytest.mark.usefixtures("env")
def test_config_guild_ids():
    os = __import__("os")
    os.environ["TEST_GUILD_IDS"] = "123,456,abc"
    config = Config()
    assert config.test_guild_ids == [123, 456]


@pytest.mark.usefixtures("env")
def test_config_database_path(tmp_path):
    import os

    os.environ["DATABASE_PATH"] = str(tmp_path / "bot.db")
    config = Config()
    assert config.database_path.name == "bot.db"
