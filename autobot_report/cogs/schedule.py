"""Discord cog for scheduling recurring reports."""
from __future__ import annotations

import logging
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from ..scheduler import get_scheduler

logger = logging.getLogger(__name__)

ReportType = Literal["weather", "crypto", "news", "summary"]
Frequency = Literal["daily", "weekly"]


class ScheduleCog(commands.Cog, name="Schedule"):
    """Slash and prefix commands for recurring report scheduling."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(
        name="schedule",
        description="Create a recurring daily or weekly report for this channel.",
    )
    @app_commands.describe(
        report_type="Type of report",
        payload="City, crypto symbol, topic, or URL to report on",
        frequency="daily or weekly",
    )
    @app_commands.choices(
        report_type=[
            app_commands.Choice(name="Weather", value="weather"),
            app_commands.Choice(name="Crypto", value="crypto"),
            app_commands.Choice(name="News", value="news"),
            app_commands.Choice(name="Summary", value="summary"),
        ],
        frequency=[
            app_commands.Choice(name="Daily", value="daily"),
            app_commands.Choice(name="Weekly", value="weekly"),
        ],
    )
    async def schedule_slash(
        self,
        interaction: discord.Interaction,
        report_type: app_commands.Choice[str],
        payload: str,
        frequency: app_commands.Choice[str],
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        if not interaction.guild:
            await interaction.followup.send("Scheduling only works in server channels.", ephemeral=True)
            return

        scheduler = get_scheduler()
        schedule_id = scheduler.add_schedule(
            guild_id=interaction.guild.id,
            channel_id=interaction.channel_id or interaction.guild.id,
            report_type=report_type.value,
            payload=payload.strip(),
            frequency=frequency.value,
        )
        await interaction.followup.send(
            f"✅ Recurring **{report_type.name}** report scheduled **{frequency.name}** "
            f"with ID `{schedule_id}`.",
            ephemeral=True,
        )

    @app_commands.command(name="schedules", description="List recurring reports for this server.")
    async def schedules_slash(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not interaction.guild:
            await interaction.followup.send("This command only works in servers.", ephemeral=True)
            return

        scheduler = get_scheduler()
        schedules = scheduler.list_schedules(interaction.guild.id)
        if not schedules:
            await interaction.followup.send("No recurring reports for this server.", ephemeral=True)
            return

        lines = ["**Recurring Reports**"]
        for s in schedules:
            lines.append(
                f"`{s.id}` • {s.report_type} • `{s.payload}` • {s.frequency}"
            )
        await interaction.followup.send("\n".join(lines), ephemeral=True)

    @app_commands.command(name="unschedule", description="Delete a recurring report by ID.")
    @app_commands.describe(schedule_id="The ID shown by /schedules")
    async def unschedule_slash(self, interaction: discord.Interaction, schedule_id: int) -> None:
        await interaction.response.defer(ephemeral=True)
        if not interaction.guild:
            await interaction.followup.send("This command only works in servers.", ephemeral=True)
            return

        scheduler = get_scheduler()
        removed = scheduler.delete_schedule(schedule_id, interaction.guild.id)
        if removed:
            await interaction.followup.send(f"✅ Schedule `{schedule_id}` removed.", ephemeral=True)
        else:
            await interaction.followup.send(
                f"❌ Schedule `{schedule_id}` not found in this server.", ephemeral=True
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ScheduleCog(bot))
