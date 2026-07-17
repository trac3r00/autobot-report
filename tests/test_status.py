"""Tests for status service."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from autobot_report.services.status import StatusService


@pytest.fixture
def mock_bot():
    bot = MagicMock()
    bot.started_at = datetime.now(timezone.utc)
    bot.guilds = [MagicMock(), MagicMock()]
    bot.latency = 0.045
    return bot


def test_status_uptime(mock_bot):
    service = StatusService(mock_bot)
    assert "0d 0h 0m" in service.uptime()


@pytest.mark.asyncio
async def test_status_api_checks(mock_bot, mock_session):
    mock_session(json_data={"gecko_says": "v10 to the moon"})
    service = StatusService(mock_bot)
    status = await service.api_status()
    assert "CoinGecko" in status
    assert status["CoinGecko"]["status"] == "OK"


def test_status_format(mock_bot):
    service = StatusService(mock_bot)
    api_status = {
        "CoinGecko": {"status": "OK"},
        "OpenWeatherMap": {"status": "DEGRADED"},
        "NewsAPI": {"status": "NOT_CONFIGURED"},
        "OpenAI": {"status": "OK"},
    }
    text = service.format(api_status)
    assert "autobot-report status" in text
    assert "2" in text
    assert "45.00" in text or "45.0" in text
    assert "OK" in text
    assert "DEGRADED" in text
