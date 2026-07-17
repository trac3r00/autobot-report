"""URL fetching and summarization service."""
from __future__ import annotations

import logging
import re
from typing import Any

from bs4 import BeautifulSoup

from ..config import CONFIG
from ..http_client import fetch_text

logger = logging.getLogger(__name__)

LOCAL_FALLBACK_PROMPT = """This is a fallback summary because the OpenAI API is not configured."""


class SummarizerService:
    """Fetch a URL and summarize its content via OpenAI or a local fallback."""

    MAX_CHARS = 4000

    async def summarize(self, url: str) -> str | None:
        """Return a short summary of the page content."""
        text = await self._fetch_text(url)
        if not text:
            return None
        return await self._summarize_text(text, url)

    async def _fetch_text(self, url: str) -> str | None:
        html = await fetch_text(url)
        if not html:
            return None
        try:
            soup = BeautifulSoup(html, "html.parser")
            for noise in soup(["script", "style", "nav", "header", "footer", "aside"]):
                noise.decompose()
            text = soup.get_text(separator="\n", strip=True)
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            return "\n".join(lines)
        except Exception as exc:
            logger.warning("Failed to parse HTML for %s: %s", url, exc)
            return None

    async def _summarize_text(self, text: str, url: str) -> str:
        truncated = text[: self.MAX_CHARS]
        if CONFIG.openai_api_key:
            try:
                return await self._openai_summary(truncated, url)
            except Exception as exc:
                logger.warning("OpenAI summary failed: %s", exc)
        return self._local_summary(truncated, url)

    async def _openai_summary(self, text: str, url: str) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=CONFIG.openai_api_key)
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful summarizer. Provide a concise 2-3 sentence summary.",
                },
                {
                    "role": "user",
                    "content": f"Summarize this article in a few sentences:\n\nURL: {url}\n\n{text}",
                },
            ],
            max_tokens=200,
            temperature=0.5,
        )
        content = response.choices[0].message.content
        return content.strip() if content else self._local_summary(text, url)

    def _local_summary(self, text: str, url: str) -> str:
        """Heuristic fallback summary using the first paragraph and sentence count."""
        sentences = re.split(r"(?<=[.!?])\s+", text)
        sentences = [s.strip() for s in sentences if s.strip()]
        if len(sentences) >= 3:
            snippet = " ".join(sentences[:3])
        else:
            snippet = text[:500]
        return (
            f"*(Fallback summary — OpenAI key not available)*\n"
            f"{snippet}\n\n"
            f"Read more: {url}"
        )

    def format(self, summary: str) -> str:
        """Format a summary for Discord."""
        return f"📋 **Summary**\n{summary}"
