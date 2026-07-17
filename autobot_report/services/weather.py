"""OpenWeatherMap integration."""
from __future__ import annotations

import logging
from typing import Any

from ..config import CONFIG
from ..http_client import safe_fetch

logger = logging.getLogger(__name__)

OPENWEATHER_BASE = "https://api.openweathermap.org/data/2.5/weather"


class WeatherService:
    """Fetch current weather conditions from OpenWeatherMap."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or CONFIG.openweathermap_api_key

    async def fetch(self, city: str) -> dict[str, Any] | None:
        """Return normalized weather data or None on failure."""
        if not self.api_key:
            logger.warning("OpenWeatherMap API key is not configured")
            return None

        data = await safe_fetch(
            OPENWEATHER_BASE,
            params={"q": city, "appid": self.api_key, "units": "metric"},
        )
        if not data:
            return None

        try:
            return {
                "city": data["name"],
                "temperature_c": data["main"]["temp"],
                "temperature_f": (data["main"]["temp"] * 9 / 5) + 32,
                "description": data["weather"][0]["description"].title(),
                "humidity": data["main"]["humidity"],
                "wind_speed": data["wind"]["speed"],
                "raw": data,
            }
        except (KeyError, IndexError) as exc:
            logger.warning("Unexpected OpenWeatherMap response: %s", exc)
            return None

    def format(self, data: dict[str, Any]) -> str:
        """Format normalized weather data as a Discord message."""
        return (
            f"🌤️ **Weather in {data['city']}**\n"
            f"• **{data['temperature_c']}°C** / {data['temperature_f']}°F\n"
            f"• Conditions: {data['description']}\n"
            f"• Humidity: {data['humidity']}%\n"
            f"• Wind: {data['wind_speed']} m/s"
        )
