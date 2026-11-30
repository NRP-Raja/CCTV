import logging
from pathlib import Path
from typing import Protocol

from cctv.storage import EventRepository


class AlertSink(Protocol):
    def on_event_start(
        self, event_id: str, category: str, zone: str | None, source_time: float
    ) -> None: ...

    def on_event_saved(
        self, event_id: str, category: str, zone: str | None, source_time: float
    ) -> None: ...


class SimulatedAlertSink:
    def __init__(
        self,
        repository: EventRepository,
        log_path: Path,
        away_mode: bool,
        light_hold_seconds: float = 5.0,
    ):
        self.repository = repository
        self.logger = logging.getLogger("cctv.alerts")
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        if not any(getattr(item, "baseFilename", None) == str(log_path.resolve()) for item in self.logger.handlers):
            self.logger.addHandler(handler)
        else:
            handler.close()
        self.logger.setLevel(logging.INFO)
        self.away_mode = away_mode
        self.light_hold_seconds = max(0.0, light_hold_seconds)
        self.light_on = False
        self.light_off_at: float | None = None

    def on_event_start(
        self, event_id: str, category: str, zone: str | None, source_time: float
    ) -> None:
        zone_label = zone or "Whole frame"
        message = f"Motion detected: {category} at {zone_label}"
        self.logger.info("Event %s started: %s", event_id, message)
        self.repository.add_alert(event_id, "motion_detected", message, source_time)
        if self.away_mode and category == "human":
            self.light_on = True
            self.light_off_at = None
            light_message = f"Virtual light on: {zone_label}"
            self.repository.add_alert(event_id, "virtual_light_on", light_message, source_time)
            self.logger.info("Event %s: %s", event_id, light_message)
            alert_message = f"Alert sent: human at {zone_label}"
            self.repository.add_alert(event_id, "alert_sent", alert_message, source_time)
            self.logger.info("Event %s: %s", event_id, alert_message)

    def on_event_saved(
        self, event_id: str, category: str, zone: str | None, source_time: float
    ) -> None:
        self.logger.info("Event %s saved", event_id)
        self.repository.add_alert(event_id, "event_saved", "Annotated event clip saved", source_time)
        if self.away_mode and category == "human":
            self.light_off_at = source_time + self.light_hold_seconds
            self.repository.add_alert(
                event_id,
                "virtual_light_off_scheduled",
                "Virtual light scheduled to turn off",
                self.light_off_at,
                status="scheduled",
            )
            self.light_on = self.light_hold_seconds > 0

    def advance(self, source_time: float) -> None:
        if self.light_off_at is not None and source_time >= self.light_off_at:
            self.light_on = False
            self.light_off_at = None

