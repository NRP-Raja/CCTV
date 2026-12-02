import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


SCHEMA_VERSION = 4
EVENT_COLUMNS = """
    id TEXT PRIMARY KEY,
    source_label TEXT NOT NULL,
    started_at REAL,
    ended_at REAL,
    created_at TEXT NOT NULL,
    duration REAL NOT NULL DEFAULT 0,
    source_duration REAL NOT NULL DEFAULT 0,
    analysis_id TEXT,
    timing_estimated INTEGER,
    detection_count INTEGER NOT NULL DEFAULT 0,
    clip_path TEXT,
    category TEXT NOT NULL DEFAULT 'unknown',
    zone TEXT,
    pre_roll_seconds REAL NOT NULL DEFAULT 0,
    warning_message TEXT,
    status TEXT NOT NULL CHECK(status IN ('recording','saved','failed','cancelled')),
    settings_json TEXT NOT NULL,
    settings_version TEXT NOT NULL,
    error_message TEXT
"""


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
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _create_events_table(self, connection: sqlite3.Connection, name: str = "events") -> None:
        connection.execute(f"CREATE TABLE {name} ({EVENT_COLUMNS})")

    def _initialise(self) -> None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='events'"
            ).fetchone()
            if not row:
                self._create_events_table(connection)
            else:
                columns = {
                    item["name"]: item["type"].upper()
                    for item in connection.execute("PRAGMA table_info(events)")
                }
                if columns.get("started_at") != "REAL":
                    self._migrate_legacy_events(connection, columns)
                else:
                    self._add_missing_columns(connection, columns)

            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    source_time REAL,
                    status TEXT NOT NULL
                );
                """
            )
            connection.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            connection.execute(
                """
                UPDATE events
                SET status='failed',
                    error_message=COALESCE(error_message, 'Processing was interrupted before finalisation.'),
                    clip_path=NULL
                WHERE status='recording'
                """
            )

    def _add_missing_columns(self, connection, columns: dict[str, str]) -> None:
        additions = {
            "source_duration": "REAL NOT NULL DEFAULT 0",
            "analysis_id": "TEXT",
            "timing_estimated": "INTEGER",
            "category": "TEXT NOT NULL DEFAULT 'unknown'",
            "zone": "TEXT",
            "pre_roll_seconds": "REAL NOT NULL DEFAULT 0",
            "warning_message": "TEXT",
        }
        for column, definition in additions.items():
            if column not in columns:
                connection.execute(f"ALTER TABLE events ADD COLUMN {column} {definition}")

    def _migrate_legacy_events(self, connection, columns: dict[str, str]) -> None:
        connection.execute("ALTER TABLE events RENAME TO events_legacy")
        self._create_events_table(connection)
        old_fields = {
            "id": "id",
            "source_label": "source_label",
            "started_at": "CAST(NULLIF(started_at, '') AS REAL)",
            "ended_at": "CAST(NULLIF(ended_at, '') AS REAL)",
            "created_at": "created_at",
            "duration": "duration",
            "detection_count": "detection_count",
            "clip_path": "clip_path",
            "status": "status",
            "settings_json": "settings_json",
            "settings_version": "settings_version",
            "error_message": "error_message",
        }
        targets = list(old_fields)
        expressions = []
        for target in targets:
            if target in columns:
                expressions.append(old_fields[target])
            elif target == "settings_version":
                expressions.append("'1.0'")
            elif target in {"duration", "detection_count"}:
                expressions.append("0")
            elif target == "status":
                expressions.append("'failed'")
            elif target == "settings_json":
                expressions.append("'{}'")
            else:
                expressions.append("NULL")
        connection.execute(
            f"INSERT INTO events ({','.join(targets)}) "
            f"SELECT {','.join(expressions)} FROM events_legacy"
        )
        connection.execute("DROP TABLE events_legacy")

    def create_event(
        self,
        source_label: str,
        settings: dict,
        source_duration: float,
        pre_roll_seconds: float,
        category: str = "unknown",
        zone: str | None = None,
        analysis_id: str | None = None,
        timing_estimated: bool | None = None,
    ) -> str:
        event_id = str(uuid.uuid4())
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO events
                (id, source_label, created_at, status, settings_json, settings_version,
                 source_duration, pre_roll_seconds, category, zone, analysis_id, timing_estimated)
                VALUES (?, ?, ?, 'recording', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    source_label[:255],
                    utc_now(),
                    json.dumps(settings),
                    "1.1",
                    max(0.0, source_duration),
                    max(0.0, pre_roll_seconds),
                    category,
                    zone,
                    analysis_id,
                    int(timing_estimated) if timing_estimated is not None else None,
                ),
            )
        return event_id

    def finalise_event(
        self,
        event_id: str,
        clip_path: Path | None,
        duration: float,
        detection_count: int,
        status: str,
        error_message: str | None = None,
        started_at: float | None = None,
        ended_at: float | None = None,
        category: str | None = None,
        zone: str | None = None,
        warning_message: str | None = None,
    ) -> None:
        if status not in {"saved", "failed", "cancelled"}:
            raise ValueError("Invalid final event status.")
        stored_path = None
        if clip_path is not None and clip_path.is_file():
            resolved_path = clip_path.resolve()
            try:
                stored_path = resolved_path.relative_to(self.db_path.parent).as_posix()
            except ValueError as exc:
                raise ValueError("Clip path must remain inside the local data directory.") from exc

        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE events
                SET clip_path=?, duration=?, detection_count=?, status=?,
                    error_message=?, started_at=?, ended_at=?,
                    category=COALESCE(?, category), zone=COALESCE(?, zone),
                    warning_message=?
                WHERE id=?
                """,
                (
                    stored_path,
                    max(0.0, duration),
                    max(0, detection_count),
                    status,
                    error_message,
                    started_at,
                    ended_at,
                    category,
                    zone,
                    warning_message,
                    event_id,
                ),
            )
            if cursor.rowcount != 1:
                raise ValueError("Event metadata could not be updated.")

    def add_alert(
        self,
        event_id: str,
        alert_type: str,
        message: str,
        source_time: float | None,
        status: str = "sent",
    ) -> str:
        alert_id = str(uuid.uuid4())
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO alerts (id,event_id,alert_type,message,created_at,source_time,status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (alert_id, event_id, alert_type, message, utc_now(), source_time, status),
            )
        return alert_id

    def list_events(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM events ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]

    def list_alerts(self, event_id: str | None = None) -> list[dict]:
        query = "SELECT * FROM alerts"
        parameters = ()
        if event_id:
            query += " WHERE event_id=?"
            parameters = (event_id,)
        query += " ORDER BY created_at DESC"
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]

    def get_setting(self, key: str, default=None):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value_json FROM app_settings WHERE key=?", (key,)
            ).fetchone()
        return json.loads(row["value_json"]) if row else default

    def set_setting(self, key: str, value) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_settings(key,value_json,updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,
                    updated_at=excluded.updated_at
                """,
                (key, json.dumps(value), utc_now()),
            )

    def delete_event(self, event_id: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT clip_path FROM events WHERE id=?", (event_id,)
            ).fetchone()
            if row is None:
                raise ValueError("Event was not found.")
            connection.execute("DELETE FROM events WHERE id=?", (event_id,))
        return row["clip_path"]
