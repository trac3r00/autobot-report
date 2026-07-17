"""Test fixtures and shared helpers."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from autobot_report.http_client import HTTPClient


@pytest.fixture
def temp_db_path():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        yield Path(tmp.name)
        try:
            os.unlink(tmp.name)
        except FileNotFoundError:
            pass


@pytest.fixture
def env(monkeypatch):
    base = {
        "DISCORD_BOT_TOKEN": "test-token",
        "OPENWEATHERMAP_API_KEY": "test-weather-key",
        "NEWS_API_KEY": "test-news-key",
        "OPENAI_API_KEY": "",
        "TEST_GUILD_IDS": "",
    }
    for key, value in base.items():
        monkeypatch.setenv(key, value)
    yield base
    for key in base:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def mock_session(monkeypatch):
    """Patch the shared HTTPClient session with a fake async request."""

    class MockResponse:
        def __init__(self, status, json_data=None, text=""):
            self.status = status
            self._json = json_data
            self._text = text

        async def json(self):
            return self._json

        async def text(self):
            return self._text

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    def factory(json_data=None, status=200, text=""):
        class FakeSession:
            def __init__(self, *args, **kwargs):
                pass

            def request(self, *args, **kwargs):
                return MockResponse(status=status, json_data=json_data, text=text)

            async def close(self):
                pass

            @property
            def closed(self):
                return False

        fake = FakeSession()
        monkeypatch.setattr(HTTPClient, "get", lambda cls=None: fake)

    return factory
