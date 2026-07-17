"""CoinGecko crypto price integration."""
from __future__ import annotations

import logging
from typing import Any

from ..http_client import safe_fetch

logger = logging.getLogger(__name__)

COINGECKO_BASE = "https://api.coingecko.com/api/v3"


class CryptoService:
    """Fetch real-time crypto prices from CoinGecko (no API key required)."""

    async def fetch(self, symbol: str) -> dict[str, Any] | None:
        """Return normalized price data or None on failure."""
        coin_id = self._symbol_to_id(symbol.lower().strip())
        data = await safe_fetch(
            f"{COINGECKO_BASE}/coins/{coin_id}",
            params={"localization": "false", "tickers": "false", "market_data": "true"},
        )
        if not data:
            return None

        try:
            market = data["market_data"]
            return {
                "name": data["name"],
                "symbol": data["symbol"],
                "price_usd": market["current_price"]["usd"],
                "market_cap_usd": market["market_cap"]["usd"],
                "change_24h_percent": market["price_change_percentage_24h"],
                "raw": data,
            }
        except (KeyError, TypeError) as exc:
            logger.warning("Unexpected CoinGecko response: %s", exc)
            return None

    def _symbol_to_id(self, symbol: str) -> str:
        """Map common ticker symbols to CoinGecko IDs."""
        mapping = {
            "btc": "bitcoin",
            "eth": "ethereum",
            "sol": "solana",
            "bnb": "binancecoin",
            "xrp": "ripple",
            "ada": "cardano",
            "doge": "dogecoin",
            "dot": "polkadot",
            "matic": "matic-network",
            "avax": "avalanche-2",
        }
        return mapping.get(symbol, symbol)

    def format(self, data: dict[str, Any]) -> str:
        """Format normalized crypto data as a Discord message."""
        change = data["change_24h_percent"]
        emoji = "📈" if change >= 0 else "📉"
        return (
            f"💰 **{data['name']} ({data['symbol'].upper()})**\n"
            f"• Price: ${data['price_usd']:,.2f} {emoji}\n"
            f"• 24h Change: {change:+.2f}%\n"
            f"• Market Cap: ${data['market_cap_usd']:,.0f}"
        )
