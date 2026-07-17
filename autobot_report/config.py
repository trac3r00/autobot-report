"""Environment-aware configuration for autobot-report."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Config:
    """Immutable-ish configuration container loaded from environment variables."""

    def __init__(self, env: dict[str, str] | None = None) -> None:
        self._env = env or dict(os.environ)

    @property
    def discord_bot_token(self) -> str:
        token = self._env.get("DISCORD_BOT_TOKEN", "")
        if not token:
            raise RuntimeError("DISCORD_BOT_TOKEN environment variable is required.")
        return token

    @property
    def command_prefix(self) -> str:
        return self._env.get("COMMAND_PREFIX", "!")

    @property
    def bot_activity(self) -> str:
        return self._env.get("BOT_ACTIVITY", "/weather, /crypto, /news, /summarize")

    @property
    def openweathermap_api_key(self) -> str | None:
        return self._env.get("OPENWEATHERMAP_API_KEY") or None

    @property
    def news_api_key(self) -> str | None:
        return self._env.get("NEWS_API_KEY") or None

    @property
    def openai_api_key(self) -> str | None:
        return self._env.get("OPENAI_API_KEY") or None

    @property
    def test_guild_ids(self) -> list[int]:
        raw = self._env.get("TEST_GUILD_IDS", "").strip()
        if not raw:
            return []
        return [int(g.strip()) for g in raw.split(",") if g.strip().isdigit()]

    @property
    def log_level(self) -> str:
        return self._env.get("LOG_LEVEL", "INFO").upper()

    @property
    def database_path(self) -> Path:
        path = Path(self._env.get("DATABASE_PATH", "./data/autobot_report.db"))
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def http_timeout(self) -> int:
        try:
            return int(self._env.get("HTTP_TIMEOUT", "10"))
        except ValueError:
            return 10


CONFIG = Config()
