import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class EventRepository:
    def __init__(self, db_path: Path):
        self.db_path = db_path.resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialise(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY,
                    source_label TEXT NOT NULL,
                    started_at TEXT,
                    ended_at TEXT,
                    created_at TEXT NOT NULL,
                    duration REAL NOT NULL DEFAULT 0,
                    detection_count INTEGER NOT NULL DEFAULT 0,
                    clip_path TEXT,
                    status TEXT NOT NULL CHECK(status IN ('recording','saved','failed','cancelled')),
                    settings_json TEXT NOT NULL,
                    settings_version TEXT NOT NULL,
                    error_message TEXT
                );
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def create_event(self, source_label: str, settings: dict) -> str:
        event_id = str(uuid.uuid4())
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO events
                (id, source_label, created_at, status, settings_json, settings_version)
                VALUES (?, ?, ?, 'recording', ?, ?)
                """,
                (event_id, source_label[:255], utc_now(), json.dumps(settings), "1.0"),
            )
        return event_id

    def finalise_event(
        self,
        event_id: str,
        clip_path: Path,
        duration: float,
        detection_count: int,
        status: str,
        error_message: str | None = None,
        started_at: str | None = None,
        ended_at: str | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE events
                SET clip_path=?, duration=?, detection_count=?, status=?,
                    error_message=?, started_at=?, ended_at=?
                WHERE id=?
                """,
                (
                    str(clip_path),
                    max(0.0, duration),
                    max(0, detection_count),
                    status,
                    error_message,
                    started_at,
                    ended_at,
                    event_id,
                ),
            )

    def list_events(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM events ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]
