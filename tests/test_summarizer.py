"""Tests for summarization service."""
from __future__ import annotations

import pytest

from autobot_report.services.summarizer import SummarizerService


@pytest.mark.usefixtures("env")
@pytest.mark.asyncio
async def test_summarizer_local_fallback(mock_session):
    html = """
    <html>
      <head><title>Article</title></head>
      <body>
        <p>First sentence of the article. Second sentence here. Third sentence for good measure.</p>
        <p>More content that should be ignored in the fallback.</p>
      </body>
    </html>
    """
    mock_session(text=html)
    service = SummarizerService()
    summary = await service.summarize("https://example.com/article")
    assert summary is not None
    assert "Fallback summary" in summary
    assert "First sentence" in summary


@pytest.mark.asyncio
async def test_summarizer_fetch_failure(mock_session):
    mock_session(text="", status=404)
    service = SummarizerService()
    summary = await service.summarize("https://example.com/404")
    assert summary is None
