"""Discord cog for summarization commands."""
from __future__ import annotations

from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from ..services.summarizer import SummarizerService


class SummarizeCog(commands.Cog, name="Summarize"):
    """Slash and prefix commands for URL summarization."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.service = SummarizerService()

    @app_commands.command(name="summarize", description="Summarize an article by URL.")
    @app_commands.describe(url="The article URL to summarize")
    async def summarize_slash(self, interaction: discord.Interaction, url: str) -> None:
        await interaction.response.defer()
        summary = await self.service.summarize(url)
        if not summary:
            await interaction.followup.send(
                f"❌ Could not fetch or summarize **{url}**.", ephemeral=True
            )
            return
        await interaction.followup.send(self.service.format(summary))

    @commands.command(name="summarize")
    async def summarize_prefix(self, ctx: commands.Context, *, url: Optional[str] = None) -> None:
        if not url:
            await ctx.send("Please provide a URL, e.g. `!summarize https://example.com/article`.")
            return
        summary = await self.service.summarize(url)
        if not summary:
            await ctx.send(f"Could not summarize **{url}**.")
            return
        await ctx.send(self.service.format(summary))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SummarizeCog(bot))
