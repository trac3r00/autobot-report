"""Health/status service for the bot and upstream APIs."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from ..config import CONFIG
from ..http_client import safe_fetch
from ..services.crypto import COINGECKO_BASE
from ..services.news import NEWSAPI_BASE
from ..services.weather import OPENWEATHER_BASE

logger = logging.getLogger(__name__)


class StatusService:
    """Collect health and uptime information about the bot and its dependencies."""

    def __init__(self, bot: "AutoBotReport") -> None:
        self.bot = bot

    def uptime(self) -> str:
        delta = datetime.now(timezone.utc) - self.bot.started_at
        days, remainder = divmod(int(delta.total_seconds()), 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{days}d {hours}h {minutes}m {seconds}s"

    async def api_status(self) -> dict[str, dict[str, Any]]:
        """Return health checks for each configured upstream API."""
        checks: dict[str, dict[str, Any]] = {}

        # CoinGecko (no key)
        cg = await safe_fetch(f"{COINGECKO_BASE}/ping")
        checks["CoinGecko"] = {
            "configured": True,
            "reachable": bool(cg),
            "status": "OK" if cg else "DEGRADED",
        }

        # OpenWeatherMap
        if CONFIG.openweathermap_api_key:
            ow = await safe_fetch(
                OPENWEATHER_BASE,
                params={"q": "London", "appid": CONFIG.openweathermap_api_key, "units": "metric"},
            )
            checks["OpenWeatherMap"] = {
                "configured": True,
                "reachable": bool(ow),
                "status": "OK" if ow else "DEGRADED",
            }
        else:
            checks["OpenWeatherMap"] = {
                "configured": False,
                "reachable": False,
                "status": "NOT_CONFIGURED",
            }

        # NewsAPI
        if CONFIG.news_api_key:
            news = await safe_fetch(
                NEWSAPI_BASE,
                params={"q": "technology", "pageSize": 1, "apiKey": CONFIG.news_api_key},
            )
            checks["NewsAPI"] = {
                "configured": True,
                "reachable": bool(news),
                "status": "OK" if news else "DEGRADED",
            }
        else:
            checks["NewsAPI"] = {
                "configured": False,
                "reachable": False,
                "status": "NOT_CONFIGURED",
            }

        # OpenAI (optional, just check API key presence, no call to save tokens)
        checks["OpenAI"] = {
            "configured": bool(CONFIG.openai_api_key),
            "reachable": bool(CONFIG.openai_api_key),
            "status": "OK" if CONFIG.openai_api_key else "NOT_CONFIGURED",
        }

        return checks

    def format(self, api_status: dict[str, dict[str, Any]]) -> str:
        """Format status report for Discord."""
        lines = [
            f"🚀 **autobot-report status**",
            f"• Uptime: {self.uptime()}",
            f"• Guilds: {len(self.bot.guilds)}",
            f"• Latency: {self.bot.latency * 1000:.2f} ms",
            "",
            "**API Health**",
        ]
        for name, check in api_status.items():
            emoji = "🟢" if check["status"] == "OK" else "🟡" if check["status"] == "DEGRADED" else "⚪"
            lines.append(f"{emoji} **{name}**: {check['status']}")
        return "\n".join(lines)
