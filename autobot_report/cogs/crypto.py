"""Discord cog for crypto price commands."""
from __future__ import annotations

from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from ..services.crypto import CryptoService


class CryptoCog(commands.Cog, name="Crypto"):
    """Slash and prefix commands for crypto prices."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.service = CryptoService()

    @app_commands.command(name="crypto", description="Get a real-time crypto price from CoinGecko.")
    @app_commands.describe(symbol="Crypto symbol, e.g. BTC or ethereum")
    async def crypto_slash(self, interaction: discord.Interaction, symbol: str) -> None:
        await interaction.response.defer()
        data = await self.service.fetch(symbol)
        if not data:
            await interaction.followup.send(
                f"❌ Could not retrieve price for **{symbol}**. Try a common symbol like BTC or ETH.",
                ephemeral=True,
            )
            return
        await interaction.followup.send(self.service.format(data))

    @commands.command(name="crypto")
    async def crypto_prefix(self, ctx: commands.Context, *, symbol: Optional[str] = None) -> None:
        if not symbol:
            await ctx.send("Please provide a crypto symbol, e.g. `!crypto BTC`.")
            return
        data = await self.service.fetch(symbol)
        if not data:
            await ctx.send(f"Could not retrieve price for **{symbol}**.")
            return
        await ctx.send(self.service.format(data))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(CryptoCog(bot))
