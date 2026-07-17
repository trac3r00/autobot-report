"""Report builder utilities for scheduled recurring reports."""
from __future__ import annotations

import asyncio
import logging
from typing import Callable, Coroutine

from .services.crypto import CryptoService
from .services.news import NewsService
from .services.weather import WeatherService

logger = logging.getLogger(__name__)

ReportBuilder = Callable[[str], Coroutine[None, None, str]]


class ReportEngine:
    """Produces formatted report strings for each schedule type."""

    def __init__(self) -> None:
        self._weather = WeatherService()
        self._crypto = CryptoService()
        self._news = NewsService()

    async def build(self, report_type: str, payload: str) -> str:
        """Build a report from a schedule payload."""
        builder = self._builders().get(report_type)
        if not builder:
            return f"Unknown report type: {report_type}"
        try:
            return await builder(payload)
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Failed to build %s report", report_type)
            return f"Failed to generate {report_type} report: {exc}"

    def _builders(self) -> dict[str, ReportBuilder]:
        return {
            "weather": self._weather_report,
            "crypto": self._crypto_report,
            "news": self._news_report,
            "summary": self._summary_report,
        }

    async def _weather_report(self, city: str) -> str:
        data = await self._weather.fetch(city)
        if not data:
            return f"⚠️ Could not fetch weather for **{city}**."
        return (
            f"🌤️ **Weather Report: {data['city']}**\n"
            f"• Temperature: {data['temperature_c']} °C / {data['temperature_f']} °F\n"
            f"• Condition: {data['description']}\n"
            f"• Humidity: {data['humidity']}%\n"
            f"• Wind: {data['wind_speed']} m/s"
        )

    async def _crypto_report(self, symbol: str) -> str:
        data = await self._crypto.fetch(symbol)
        if not data:
            return f"⚠️ Could not fetch crypto price for **{symbol}**."
        return (
            f"💰 **Crypto Report: {data['name']} ({data['symbol'].upper()})**\n"
            f"• Price: ${data['price_usd']:,.2f}\n"
            f"• 24h Change: {data['change_24h_percent']:.2f}%\n"
            f"• Market Cap: ${data['market_cap_usd']:,.0f}"
        )

    async def _news_report(self, topic: str) -> str:
        data = await self._news.fetch(topic)
        if not data:
            return f"⚠️ Could not fetch news for **{topic}**."
        lines = [f"📰 **News Report: {topic}**"]
        for article in data[:5]:
            lines.append(f"• [{article['title']}]({article['url']})")
        return "\n".join(lines)

    async def _summary_report(self, url: str) -> str:
        # Import lazily to avoid circular imports and heavy dependencies at startup.
        from .services.summarizer import SummarizerService

        summarizer = SummarizerService()
        summary = await summarizer.summarize(url)
        if not summary:
            return f"⚠️ Could not summarize **{url}**."
        return f"📋 **Summary Report**\n{summary}"


REPORT_ENGINE = ReportEngine()
