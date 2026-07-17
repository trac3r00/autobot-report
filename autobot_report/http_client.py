"""Shared HTTP client and utilities for autobot-report."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp

from .config import CONFIG

logger = logging.getLogger(__name__)


class HTTPClient:
    """Singleton-ish aiohttp ClientSession wrapper with timeout and user-agent."""

    _instance: aiohttp.ClientSession | None = None

    @classmethod
    def get(cls) -> aiohttp.ClientSession:
        if cls._instance is None or cls._instance.closed:
            timeout = aiohttp.ClientTimeout(total=CONFIG.http_timeout)
            headers = {
                "User-Agent": (
                    "autobot-report/1.0 (+https://github.com/trac3r00/autobot-report)"
                )
            }
            cls._instance = aiohttp.ClientSession(timeout=timeout, headers=headers)
        return cls._instance

    @classmethod
    async def close(cls) -> None:
        if cls._instance and not cls._instance.closed:
            await cls._instance.close()
            cls._instance = None


async def safe_fetch(
    url: str,
    method: str = "GET",
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Fetch JSON from a URL with graceful error handling.

    Returns ``None`` when the request fails, logs details at DEBUG level.
    """
    session = HTTPClient.get()
    try:
        async with session.request(
            method=method,
            url=url,
            params=params,
            headers=headers,
            json=json_body,
            raise_for_status=False,
        ) as response:
            body = await response.text()
            if response.status >= 400:
                logger.warning("HTTP %s for %s: %s", response.status, url, body[:200])
                return None
            try:
                return await response.json()
            except aiohttp.ContentTypeError:
                logger.warning("Non-JSON response from %s: %s", url, body[:200])
                return None
    except aiohttp.ClientError as exc:
        logger.warning("Network error for %s: %s", url, exc)
        return None
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Unexpected error for %s: %s", url, exc)
        return None


async def fetch_text(url: str, headers: dict[str, str] | None = None) -> str | None:
    """Fetch plain text from a URL, returning ``None`` on failure."""
    session = HTTPClient.get()
    try:
        async with session.request(
            "GET",
            url=url,
            headers=headers,
            raise_for_status=False,
        ) as response:
            if response.status >= 400:
                logger.warning("HTTP %s for %s", response.status, url)
                return None
            return await response.text()
    except aiohttp.ClientError as exc:
        logger.warning("Network error for %s: %s", url, exc)
        return None


def format_number(value: float | int | None, suffix: str = "") -> str:
    """Pretty-print a number with a suffix."""
    if value is None:
        return "N/A"
    return f"{value:,.2f}{suffix}"
