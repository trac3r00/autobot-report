"""Main Discord bot client for autobot-report."""
from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import discord
from discord.ext import commands

from .config import CONFIG
from .database import get_db
from .http_client import HTTPClient
from .scheduler import SchedulerManager, get_scheduler

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Configure structured-ish logging for the bot."""
    level = getattr(logging, CONFIG.log_level, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        stream=sys.stdout,
    )


class AutoBotReport(commands.Bot):
    """Production Discord bot for automated reports."""

    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(
            command_prefix=CONFIG.command_prefix,
            intents=intents,
            status=discord.Status.online,
            activity=discord.Game(name=CONFIG.bot_activity),
        )
        self.started_at = datetime.now(timezone.utc)
        self.scheduler_manager: SchedulerManager | None = None

    async def setup_hook(self) -> None:
        """Initialize the DB, HTTP client, and load cogs before login."""
        get_db().init()
        cogs_dir = Path(__file__).parent / "cogs"
        for cog_file in sorted(cogs_dir.glob("*.py")):
            if cog_file.name.startswith("_"):
                continue
            module_name = f"autobot_report.cogs.{cog_file.stem}"
            try:
                await self.load_extension(module_name)
                logger.info("Loaded cog %s", module_name)
            except Exception as exc:
                logger.exception("Failed to load cog %s: %s", module_name, exc)

        # Sync commands to test guilds for faster iteration, or globally otherwise.
        if CONFIG.test_guild_ids:
            for guild_id in CONFIG.test_guild_ids:
                guild = discord.Object(id=guild_id)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
                logger.info("Synced commands to test guild %s", guild_id)
        else:
            await self.tree.sync()
            logger.info("Synced commands globally")

    async def on_ready(self) -> None:
        """Start the scheduler once the bot is connected."""
        self.scheduler_manager = get_scheduler(self)
        self.scheduler_manager.start()
        logger.info(
            "Logged in as %s (ID: %s) in %.2f seconds",
            self.user,
            self.user.id,
            self.uptime_seconds(),
        )

    async def close(self) -> None:
        """Gracefully shutdown the scheduler and HTTP client."""
        if self.scheduler_manager:
            self.scheduler_manager.shutdown()
        await HTTPClient.close()
        await super().close()

    def uptime_seconds(self) -> float:
        return (datetime.now(timezone.utc) - self.started_at).total_seconds()

    async def on_command_error(self, ctx: commands.Context, error: Any) -> None:
        if isinstance(error, commands.CommandNotFound):
            return
        logger.error("Command error in %s: %s", ctx.command, error)
        await ctx.send(f"An error occurred while processing that command: {error}")

    async def on_tree_error(self, interaction: discord.Interaction, error: Any) -> None:
        logger.error("App command error in %s: %s", interaction.command, error)
        try:
            if interaction.response.is_done():
                await interaction.followup.send(
                    "An error occurred while processing this command.", ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    "An error occurred while processing this command.", ephemeral=True
                )
        except Exception:
            logger.exception("Failed to send error response")


def main() -> None:
    """Entry point for the bot."""
    setup_logging()
    bot = AutoBotReport()
    bot.run(CONFIG.discord_bot_token, log_handler=None)


if __name__ == "__main__":
    main()
