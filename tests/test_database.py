"""Tests for the SQLite database layer."""
from __future__ import annotations

import pytest

from autobot_report.database import Database


@pytest.fixture
def db(temp_db_path):
    database = Database(temp_db_path)
    database.init()
    return database


def test_add_and_get_schedule(db):
    sid = db.add_schedule(1, 2, "weather", "Seoul", "daily")
    assert isinstance(sid, int)
    schedule = db.get_schedule(sid)
    assert schedule is not None
    assert schedule.guild_id == 1
    assert schedule.channel_id == 2
    assert schedule.report_type == "weather"
    assert schedule.payload == "Seoul"
    assert schedule.frequency == "daily"


def test_list_schedules_by_guild(db):
    db.add_schedule(1, 10, "crypto", "BTC", "daily")
    db.add_schedule(1, 10, "news", "AI", "weekly")
    db.add_schedule(2, 20, "weather", "Busan", "daily")

    guild1 = db.list_schedules(guild_id=1)
    assert len(guild1) == 2

    all_schedules = db.get_all_schedules()
    assert len(all_schedules) == 3


def test_delete_schedule(db):
    sid = db.add_schedule(1, 10, "news", "Tesla", "daily")
    assert db.delete_schedule(sid, guild_id=1) is True
    assert db.get_schedule(sid) is None
    assert db.delete_schedule(sid, guild_id=1) is False


def test_user_preferences(db):
    db.set_user_preference(123, default_city="Seoul", timezone="Asia/Seoul")
    prefs = db.get_user_preference(123)
    assert prefs["default_city"] == "Seoul"
    assert prefs["timezone"] == "Asia/Seoul"

    db.set_user_preference(123, default_crypto="ETH")
    prefs = db.get_user_preference(123)
    assert prefs["default_crypto"] == "ETH"
    assert prefs["default_city"] == "Seoul"

    assert db.delete_user_preference(123) is True
    assert db.get_user_preference(123) is None
