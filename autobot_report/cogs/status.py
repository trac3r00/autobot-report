"""Discord cog for bot status and health checks."""
from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from ..services.status import StatusService


class StatusCog(commands.Cog, name="Status"):
    """Slash and prefix commands for bot health status."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.service = StatusService(bot)

    @app_commands.command(name="status", description="Show bot health, uptime, and API status.")
    async def status_slash(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        api_status = await self.service.api_status()
        await interaction.followup.send(self.service.format(api_status))

    @commands.command(name="status")
    async def status_prefix(self, ctx: commands.Context) -> None:
        api_status = await self.service.api_status()
        await ctx.send(self.service.format(api_status))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(StatusCog(bot))
