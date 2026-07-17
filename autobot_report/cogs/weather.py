"""Discord cog for weather commands."""
from __future__ import annotations

from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from ..services.weather import WeatherService


class WeatherCog(commands.Cog, name="Weather"):
    """Slash and prefix commands for current weather."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.service = WeatherService()

    @app_commands.command(name="weather", description="Get the current weather for a city.")
    @app_commands.describe(city="City name, e.g. London or New York")
    async def weather_slash(self, interaction: discord.Interaction, city: str) -> None:
        await interaction.response.defer()
        data = await self.service.fetch(city)
        if not data:
            await interaction.followup.send(
                f"❌ Could not retrieve weather for **{city}**. Check the city name or API key.",
                ephemeral=True,
            )
            return
        await interaction.followup.send(self.service.format(data))

    @commands.command(name="weather")
    async def weather_prefix(
        self, ctx: commands.Context, *, city: Optional[str] = None
    ) -> None:
        if not city:
            await ctx.send("Please provide a city name, e.g. `!weather London`.")
            return
        data = await self.service.fetch(city)
        if not data:
            await ctx.send(f"Could not retrieve weather for **{city}**.")
            return
        await ctx.send(self.service.format(data))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WeatherCog(bot))
