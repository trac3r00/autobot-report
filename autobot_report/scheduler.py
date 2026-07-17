"""APScheduler integration for recurring report delivery."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from .database import Database, get_db
from .report_engine import REPORT_ENGINE

logger = logging.getLogger(__name__)


class SchedulerManager:
    """Manages APScheduler, schedule persistence, and report dispatch."""

    def __init__(
        self,
        bot: "AutoBotReport",
        db: Database | None = None,
    ) -> None:
        self.bot = bot
        self.db = db or get_db()
        self.scheduler = AsyncIOScheduler(timezone="UTC")

    def start(self) -> None:
        """Start the scheduler and restore persisted schedules."""
        logger.info("Starting scheduler manager")
        self.scheduler.start()
        for schedule in self.db.get_all_schedules():
            self._register_schedule(schedule)

    def shutdown(self) -> None:
        """Stop the scheduler."""
        logger.info("Shutting down scheduler manager")
        self.scheduler.shutdown(wait=False)

    def add_schedule(
        self,
        guild_id: int,
        channel_id: int,
        report_type: str,
        payload: str,
        frequency: str,
    ) -> int:
        """Persist a new schedule and register its job."""
        schedule_id = self.db.add_schedule(
            guild_id=guild_id,
            channel_id=channel_id,
            report_type=report_type,
            payload=payload,
            frequency=frequency,
        )
        schedule = self.db.get_schedule(schedule_id)
        if schedule is None:  # pragma: no cover - safety
            raise RuntimeError("Schedule was not persisted")
        self._register_schedule(schedule)
        return schedule_id

    def delete_schedule(self, schedule_id: int, guild_id: int) -> bool:
        """Remove a schedule from the DB and the scheduler."""
        removed = self.db.delete_schedule(schedule_id, guild_id)
        if removed:
            job_id = self._job_id(schedule_id)
            try:
                self.scheduler.remove_job(job_id)
            except Exception:
                pass
        return removed

    def list_schedules(self, guild_id: int) -> list:
        return self.db.list_schedules(guild_id)

    def _register_schedule(self, schedule) -> None:
        trigger = self._trigger_for(schedule.frequency)
        job_id = self._job_id(schedule.id)
        self.scheduler.add_job(
            self._dispatch,
            trigger=trigger,
            id=job_id,
            replace_existing=True,
            args=(schedule.id,),
        )
        logger.info("Registered job %s for schedule %s", job_id, schedule.id)

    def _trigger_for(self, frequency: str) -> CronTrigger:
        if frequency == "daily":
            return CronTrigger(hour=9, minute=0)
        return CronTrigger(day_of_week="mon", hour=9, minute=0)

    def _job_id(self, schedule_id: int | None) -> str:
        return f"schedule_{schedule_id}"

    async def _dispatch(self, schedule_id: int) -> None:
        """Build and deliver a report to its configured channel."""
        schedule = self.db.get_schedule(schedule_id)
        if not schedule:
            logger.warning("Schedule %s no longer exists, skipping", schedule_id)
            return

        try:
            report = await REPORT_ENGINE.build(schedule.report_type, schedule.payload)
        except Exception as exc:
            logger.exception("Error building report for schedule %s", schedule_id)
            report = f"Error generating report: {exc}"

        def send():
            channel = self.bot.get_channel(schedule.channel_id)
            if channel is None:
                logger.warning(
                    "Channel %s not found for schedule %s", schedule.channel_id, schedule_id
                )
                return
            asyncio.run_coroutine_threadsafe(
                channel.send(report), self.bot.loop
            ).result(timeout=30)

        try:
            await asyncio.to_thread(send)
            logger.info("Dispatched schedule %s to channel %s", schedule_id, schedule.channel_id)
        except Exception:
            logger.exception("Failed to dispatch schedule %s", schedule_id)

    async def dispatch_now(self, schedule_id: int) -> bool:
        """Manually dispatch a schedule immediately."""
        schedule = self.db.get_schedule(schedule_id)
        if not schedule:
            return False
        await self._dispatch(schedule_id)
        return True


SCHEDULER_MANAGER: SchedulerManager | None = None


def get_scheduler(bot: "AutoBotReport" | None = None) -> SchedulerManager:
    """Return the scheduler manager, creating one if needed."""
    global SCHEDULER_MANAGER
    if SCHEDULER_MANAGER is None:
        if bot is None:
            raise RuntimeError("Bot is required to initialize scheduler manager")
        SCHEDULER_MANAGER = SchedulerManager(bot)
    return SCHEDULER_MANAGER
