"""Tests for external API service integrations."""
from __future__ import annotations

import pytest

from autobot_report.services.crypto import CryptoService
from autobot_report.services.news import NewsService
from autobot_report.services.weather import WeatherService


@pytest.mark.asyncio
async def test_weather_fetch_success(mock_session):
    payload = {
        "name": "Seoul",
        "main": {"temp": 15.0, "humidity": 60},
        "weather": [{"description": "clear sky"}],
        "wind": {"speed": 3.5},
    }
    mock_session(json_data=payload)
    service = WeatherService(api_key="test-weather-key")
    data = await service.fetch("Seoul")
    assert data is not None
    assert data["city"] == "Seoul"
    assert data["temperature_c"] == 15.0
    assert data["temperature_f"] == pytest.approx(59.0, rel=1e-3)
    assert "15.0" in service.format(data)


@pytest.mark.asyncio
async def test_weather_fetch_missing_api_key():
    service = WeatherService(api_key=None)
    data = await service.fetch("Seoul")
    assert data is None


@pytest.mark.asyncio
async def test_crypto_fetch_success(mock_session):
    payload = {
        "name": "Bitcoin",
        "symbol": "btc",
        "market_data": {
            "current_price": {"usd": 65000.0},
            "market_cap": {"usd": 1200000000000},
            "price_change_percentage_24h": 2.5,
        },
    }
    mock_session(json_data=payload)
    service = CryptoService()
    data = await service.fetch("BTC")
    assert data is not None
    assert data["name"] == "Bitcoin"
    assert data["price_usd"] == 65000.0
    assert data["change_24h_percent"] == 2.5


@pytest.mark.asyncio
async def test_crypto_fetch_failure(mock_session):
    mock_session(json_data=None, status=500)
    service = CryptoService()
    data = await service.fetch("BTC")
    assert data is None


@pytest.mark.asyncio
async def test_news_fetch_success(mock_session):
    payload = {
        "articles": [
            {
                "title": "AI breakthrough",
                "url": "https://example.com/ai",
                "source": {"name": "Tech News"},
                "publishedAt": "2024-01-01T00:00:00Z",
            }
        ]
    }
    mock_session(json_data=payload)
    service = NewsService(api_key="test-news-key")
    articles = await service.fetch("AI")
    assert articles is not None
    assert len(articles) == 1
    assert articles[0]["title"] == "AI breakthrough"
    assert "AI breakthrough" in service.format(articles, "AI")


@pytest.mark.asyncio
async def test_news_fetch_missing_api_key():
    service = NewsService(api_key=None)
    articles = await service.fetch("AI")
    assert articles is None
