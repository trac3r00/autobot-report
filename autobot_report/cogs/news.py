"""Discord cog for news commands."""
from __future__ import annotations

from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from ..services.news import NewsService


class NewsCog(commands.Cog, name="News"):
    """Slash and prefix commands for news headlines."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.service = NewsService()

    @app_commands.command(name="news", description="Get top news headlines for a topic.")
    @app_commands.describe(topic="News topic, e.g. artificial intelligence or Tesla")
    async def news_slash(self, interaction: discord.Interaction, topic: str) -> None:
        await interaction.response.defer()
        articles = await self.service.fetch(topic)
        if articles is None:
            await interaction.followup.send(
                "❌ Could not retrieve news. Is the NewsAPI key configured?",
                ephemeral=True,
            )
            return
        await interaction.followup.send(self.service.format(articles, topic))

    @commands.command(name="news")
    async def news_prefix(self, ctx: commands.Context, *, topic: Optional[str] = None) -> None:
        if not topic:
            await ctx.send("Please provide a news topic, e.g. `!news Tesla`.")
            return
        articles = await self.service.fetch(topic)
        if articles is None:
            await ctx.send("Could not retrieve news.")
            return
        await ctx.send(self.service.format(articles, topic))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(NewsCog(bot))
