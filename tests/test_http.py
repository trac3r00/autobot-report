"""Tests for the HTTP client helper."""
from __future__ import annotations

import pytest

from autobot_report.http_client import safe_fetch


@pytest.mark.asyncio
async def test_safe_fetch_success(mock_session):
    mock_session(json_data={"ok": True})
    result = await safe_fetch("https://example.com/api")
    assert result == {"ok": True}


@pytest.mark.asyncio
async def test_safe_fetch_http_error(mock_session):
    mock_session(json_data=None, status=503, text="Service Unavailable")
    result = await safe_fetch("https://example.com/api")
    assert result is None


@pytest.mark.asyncio
async def test_safe_fetch_non_json(mock_session):
    mock_session(text="not json", status=200)
    result = await safe_fetch("https://example.com/api")
    assert result is None
