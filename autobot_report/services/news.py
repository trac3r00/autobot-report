"""NewsAPI headlines integration."""
from __future__ import annotations

import logging
from typing import Any

from ..config import CONFIG
from ..http_client import safe_fetch

logger = logging.getLogger(__name__)

NEWSAPI_BASE = "https://newsapi.org/v2/everything"


class NewsService:
    """Fetch top headlines from NewsAPI."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or CONFIG.news_api_key

    async def fetch(self, topic: str) -> list[dict[str, Any]] | None:
        """Return normalized article list or None on failure."""
        if not self.api_key:
            logger.warning("NewsAPI key is not configured")
            return None

        data = await safe_fetch(
            NEWSAPI_BASE,
            params={
                "q": topic,
                "sortBy": "relevancy",
                "pageSize": 5,
                "language": "en",
                "apiKey": self.api_key,
            },
        )
        if not data:
            return None

        articles = data.get("articles")
        if not isinstance(articles, list):
            logger.warning("Unexpected NewsAPI response structure")
            return None

        return [
            {
                "title": article.get("title", "Untitled"),
                "url": article.get("url", ""),
                "source": article.get("source", {}).get("name", "Unknown"),
                "published_at": article.get("publishedAt", ""),
            }
            for article in articles
        ]

    def format(self, articles: list[dict[str, Any]], topic: str) -> str:
        """Format normalized articles as a Discord message."""
        if not articles:
            return f"No news found for **{topic}**."
        lines = [f"📰 **Top News: {topic}**"]
        for article in articles:
            lines.append(f"• [{article['title']}]({article['url']}) — {article['source']}")
        return "\n".join(lines)
