"""Tests for the report engine and scheduler."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from autobot_report.database import Database
from autobot_report.report_engine import ReportEngine


@pytest.mark.asyncio
async def test_report_engine_weather(mock_session):
    payload = {
        "name": "Seoul",
        "main": {"temp": 20.0, "humidity": 55},
        "weather": [{"description": "few clouds"}],
        "wind": {"speed": 2.1},
    }
    mock_session(json_data=payload)
    engine = ReportEngine()
    engine._weather.api_key = "test-weather-key"
    report = await engine.build("weather", "Seoul")
    assert "Seoul" in report
    assert "20" in report


@pytest.mark.asyncio
async def test_report_engine_crypto(mock_session):
    payload = {
        "name": "Ethereum",
        "symbol": "eth",
        "market_data": {
            "current_price": {"usd": 2500.0},
            "market_cap": {"usd": 300000000000},
            "price_change_percentage_24h": -1.2,
        },
    }
    mock_session(json_data=payload)
    engine = ReportEngine()
    report = await engine.build("crypto", "ETH")
    assert "Ethereum" in report
    assert "$2,500.00" in report


@pytest.mark.asyncio
async def test_report_engine_unknown_type():
    engine = ReportEngine()
    report = await engine.build("stocks", "AAPL")
    assert "Unknown report type" in report


def test_scheduler_add_and_delete(temp_db_path):
    from autobot_report.scheduler import SchedulerManager

    db = Database(temp_db_path)
    db.init()
    bot = MagicMock()
    scheduler = SchedulerManager(bot, db=db)
    scheduler.scheduler = MagicMock()
    scheduler.scheduler.add_job = MagicMock()
    scheduler.scheduler.remove_job = MagicMock()

    sid = scheduler.add_schedule(1, 2, "weather", "Seoul", "daily")
    assert sid is not None
    schedules = scheduler.list_schedules(1)
    assert len(schedules) == 1

    removed = scheduler.delete_schedule(sid, 1)
    assert removed is True
    assert len(scheduler.list_schedules(1)) == 0


def test_scheduler_delete_wrong_guild(temp_db_path):
    from autobot_report.scheduler import SchedulerManager

    db = Database(temp_db_path)
    db.init()
    bot = MagicMock()
    scheduler = SchedulerManager(bot, db=db)
    scheduler.scheduler = MagicMock()
    scheduler.scheduler.add_job = MagicMock()

    sid = scheduler.add_schedule(1, 2, "crypto", "BTC", "weekly")
    assert scheduler.delete_schedule(sid, guild_id=999) is False
