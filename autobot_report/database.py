"""SQLite persistence layer for schedules and user preferences."""
from __future__ import annotations

import asyncio
import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .config import CONFIG

logger = logging.getLogger(__name__)


@dataclass
class Schedule:
    """Represents a recurring report schedule."""

    id: int | None
    guild_id: int
    channel_id: int
    report_type: str
    payload: str
    frequency: str
    created_at: datetime
    updated_at: datetime


class Database:
    """Thread-safe-ish SQLite database access using a dedicated thread."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.path = str(db_path or CONFIG.database_path)
        self._local = threading_local()

    def _connection(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            self._local.conn = conn
        return conn

    def init(self) -> None:
        """Create required tables if they do not exist."""
        conn = self._connection()
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                report_type TEXT NOT NULL CHECK(report_type IN ('weather', 'crypto', 'news', 'summary')),
                payload TEXT NOT NULL,
                frequency TEXT NOT NULL CHECK(frequency IN ('daily', 'weekly')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id INTEGER PRIMARY KEY,
                default_city TEXT,
                default_crypto TEXT,
                default_news_topic TEXT,
                timezone TEXT DEFAULT 'UTC',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.commit()

    def add_schedule(
        self,
        guild_id: int,
        channel_id: int,
        report_type: str,
        payload: str,
        frequency: str,
    ) -> int:
        """Add a new schedule and return its row id."""
        now = datetime.now(timezone.utc).isoformat()
        conn = self._connection()
        cursor = conn.execute(
            """
            INSERT INTO schedules (guild_id, channel_id, report_type, payload, frequency, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (guild_id, channel_id, report_type, payload, frequency, now, now),
        )
        conn.commit()
        return cursor.lastrowid

    def delete_schedule(self, schedule_id: int, guild_id: int) -> bool:
        """Delete a schedule by id scoped to a guild."""
        conn = self._connection()
        cursor = conn.execute(
            "DELETE FROM schedules WHERE id = ? AND guild_id = ?",
            (schedule_id, guild_id),
        )
        conn.commit()
        return cursor.rowcount > 0

    def list_schedules(self, guild_id: int | None = None) -> list[Schedule]:
        """List schedules, optionally filtered by guild."""
        conn = self._connection()
        if guild_id is not None:
            rows = conn.execute(
                "SELECT * FROM schedules WHERE guild_id = ? ORDER BY created_at",
                (guild_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM schedules ORDER BY created_at").fetchall()
        return [self._row_to_schedule(row) for row in rows]

    def get_schedule(self, schedule_id: int) -> Schedule | None:
        """Fetch a single schedule by id."""
        conn = self._connection()
        row = conn.execute(
            "SELECT * FROM schedules WHERE id = ?", (schedule_id,)
        ).fetchone()
        return self._row_to_schedule(row) if row else None

    def get_all_schedules(self) -> list[Schedule]:
        """Return every schedule."""
        return self.list_schedules()

    def set_user_preference(self, user_id: int, **kwargs: Any) -> None:
        """Upsert a user preference record."""
        now = datetime.now(timezone.utc).isoformat()
        allowed = {"default_city", "default_crypto", "default_news_topic", "timezone"}
        fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
        if not fields:
            return
        fields["updated_at"] = now

        conn = self._connection()
        columns = ["user_id"] + list(fields.keys())
        placeholders = ["?"] * len(columns)
        values = [user_id] + list(fields.values())
        updates = ", ".join(f"{k}=excluded.{k}" for k in fields)
        conn.execute(
            f"""
            INSERT INTO user_preferences ({', '.join(columns)})
            VALUES ({', '.join(placeholders)})
            ON CONFLICT(user_id) DO UPDATE SET {updates}
            """,
            values,
        )
        conn.commit()

    def get_user_preference(self, user_id: int) -> dict[str, Any] | None:
        """Fetch user preferences."""
        conn = self._connection()
        row = conn.execute(
            "SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)
        ).fetchone()
        if not row:
            return None
        return dict(row)

    def delete_user_preference(self, user_id: int) -> bool:
        """Delete a user's preference record."""
        conn = self._connection()
        cursor = conn.execute(
            "DELETE FROM user_preferences WHERE user_id = ?", (user_id,)
        )
        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def _row_to_schedule(row: sqlite3.Row) -> Schedule:
        return Schedule(
            id=row["id"],
            guild_id=row["guild_id"],
            channel_id=row["channel_id"],
            report_type=row["report_type"],
            payload=row["payload"],
            frequency=row["frequency"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )


# Thread-local storage for SQLite connections so the Database object can be
# used safely from the APScheduler thread pool.
class threading_local:
    """Minimal threading.local replacement."""

    def __init__(self) -> None:
        import threading

        self._local = threading.local()

    def __getattr__(self, name: str) -> Any:
        try:
            return getattr(self._local, name)
        except AttributeError:
            raise AttributeError(name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name == "_local":
            super().__setattr__(name, value)
        else:
            setattr(self._local, name, value)


DB = Database()


def get_db() -> Database:
    """Return the global database instance."""
    return DB
