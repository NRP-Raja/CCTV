import json
import logging
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from cctv.alerts import AlertSink
from cctv.config import DetectionSettings
from cctv.storage import EventRepository


@dataclass(frozen=True)
class BufferedFrame:
    frame: np.ndarray
    frame_number: int
    motion: bool
    contours: tuple


@dataclass(frozen=True)
class RecordedEvent:
    event_id: str
    clip_path: Path
    started_at: float
    ended_at: float
    duration: float
    detection_count: int
    status: str
    warning: str | None = None


class EventRecorder:
    def __init__(
        self,
        clips_dir: Path,
        repository: EventRepository,
        alerts: AlertSink,
        fps: float,
        width: int,
        height: int,
        source_label: str,
        source_duration: float,
        settings: DetectionSettings,
        category: str,
        zone: str | None,
        analysis_id: str | None = None,
        timing_estimated: bool | None = None,
    ):
        self.clips_dir = clips_dir.resolve()
        self.repository = repository
        self.alerts = alerts
        self.fps = fps
        self.width = width
        self.height = height
        self.source_label = source_label
        self.source_duration = source_duration
        self.settings = settings
        self.category = category
        self.zone = zone
        self.analysis_id = analysis_id
        self.timing_estimated = timing_estimated
        self.event_id: str | None = None
        self.clip_path: Path | None = None
        self.writer = None
        self.started_at = 0.0
        self.ended_at = 0.0
        self.detection_count = 0

    def start(self, pre_roll: list[BufferedFrame]) -> None:
        self.event_id = self.repository.create_event(
            self.source_label,
            self.settings.to_dict(),
            self.source_duration,
            self.settings.pre_roll_seconds,
            category=self.category,
            zone=self.zone,
            analysis_id=self.analysis_id,
            timing_estimated=self.timing_estimated,
        )
        name = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}.mp4"
        self.clip_path = self.clips_dir / name
        self.writer = cv2.VideoWriter(
            str(self.clip_path),
            cv2.VideoWriter_fourcc(*"mp4v"),
            self.fps,
            (self.width, self.height),
        )
        if not self.writer.isOpened():
            self.writer.release()
            self.writer = None
            self.repository.finalise_event(
                self.event_id, None, 0, 0, "failed", error_message="Could not create MP4 clip."
            )
            raise RuntimeError("OpenCV could not create a playable MP4 writer.")
        if pre_roll:
            self.started_at = pre_roll[0].frame_number / self.fps
        else:
            self.started_at = 0.0
        self.alerts.on_event_start(self.event_id, self.category, self.zone, self.started_at)
        for item in pre_roll:
            self.write(item.frame, item.frame_number, item.motion, item.contours, pre_roll=True)

    def write(
        self,
        frame: np.ndarray,
        frame_number: int,
        motion: bool,
        contours: tuple = (),
        pre_roll: bool = False,
    ) -> None:
        if self.writer is None:
            raise RuntimeError("Cannot write an event before its clip writer starts.")
        timestamp = frame_number / self.fps
        annotated = frame.copy()
        if not pre_roll:
            for contour in contours:
                x, y, width, height = cv2.boundingRect(contour)
                cv2.rectangle(annotated, (x, y), (x + width, y + height), (0, 220, 0), 2)
                cv2.putText(
                    annotated,
                    self.category.title(),
                    (x, max(14, y - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 220, 0),
                    1,
                    cv2.LINE_AA,
                )
        parts = [self.category.title(), self.zone or "Whole frame", self._format_time(timestamp)]
        if pre_roll:
            parts.append("Pre-roll")
        label = " | ".join(parts)
        (text_width, text_height), _ = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1
        )
        cv2.rectangle(annotated, (8, 8), (text_width + 20, text_height + 22), (20, 20, 20), -1)
        cv2.putText(
            annotated,
            label,
            (14, text_height + 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
        for zone in self.settings.zones:
            x1 = round(zone.x_pct * self.width / 100)
            y1 = round(zone.y_pct * self.height / 100)
            x2 = round((zone.x_pct + zone.width_pct) * self.width / 100)
            y2 = round((zone.y_pct + zone.height_pct) * self.height / 100)
            color = (160, 160, 160) if zone.mode == "include" else (110, 110, 110)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
            cv2.putText(
                annotated,
                zone.name,
                (x1 + 3, max(12, y1 + 14)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                color,
                1,
                cv2.LINE_AA,
            )
        self.writer.write(annotated)
        self.ended_at = timestamp
        if motion:
            self.detection_count += 1

    def finish(
        self,
        status: str = "saved",
        error: str | None = None,
        on_finalise: Callable[[], None] | None = None,
    ) -> RecordedEvent | None:
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        if not self.event_id or not self.clip_path:
            return None

        if on_finalise:
            on_finalise()
        if status != "failed" and self.clip_path.is_file() and self._is_playable(self.clip_path):
            actual_path = self.clip_path
        else:
            actual_path = None
            self.clip_path.unlink(missing_ok=True)
            if status == "saved":
                status = "failed"
                error = error or "The recorded clip could not be reopened."

        duration = max(0.0, self.ended_at - self.started_at)
        final_status = status if status in {"saved", "cancelled"} and actual_path else "failed"
        if final_status == "failed":
            actual_path = None
        warning = self._reencode_h264(actual_path) if actual_path else None
        self.repository.finalise_event(
            self.event_id,
            actual_path,
            duration,
            self.detection_count,
            final_status,
            error_message=error,
            started_at=self.started_at,
            ended_at=self.ended_at,
            category=self.category,
            zone=self.zone,
            warning_message=warning,
        )
        if actual_path:
            sidecar_path = actual_path.with_suffix(".json")
            sidecar_path.write_text(
                json.dumps(
                    {
                        "event_id": self.event_id,
                        "source": self.source_label,
                        "started_at": self.started_at,
                        "ended_at": self.ended_at,
                        "category": self.category,
                        "zone": self.zone,
                        "settings": self.settings.to_dict(),
                        "software_version": "1.1",
                        "video_codec": "H.264" if warning is None else "MPEG-4 Part 2",
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        if final_status == "saved":
            self.alerts.on_event_saved(self.event_id, self.category, self.zone, self.ended_at)
        return RecordedEvent(
            self.event_id,
            actual_path or self.clip_path,
            self.started_at,
            self.ended_at,
            duration,
            self.detection_count,
            final_status,
            warning,
        )

    @staticmethod
    def _is_playable(path: Path) -> bool:
        capture = cv2.VideoCapture(str(path))
        try:
            ok, _ = capture.read()
            return capture.isOpened() and ok
        finally:
            capture.release()

    @classmethod
    def _reencode_h264(cls, path: Path | None) -> str | None:
        if path is None:
            return None
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg is None:
            return "FFmpeg was not found; this clip remains in its original codec."
        temporary = path.with_name(f"{path.stem}.h264-tmp.mp4")
        try:
            subprocess.run(
                [
                    ffmpeg,
                    "-nostdin",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(path),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    "-an",
                    str(temporary),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=300,
            )
            if not cls._is_playable(temporary):
                raise RuntimeError("The re-encoded clip did not pass the playback check.")
            temporary.replace(path)
            return None
        except (OSError, RuntimeError, subprocess.SubprocessError):
            logging.getLogger("cctv.recorder").exception("H.264 re-encoding failed")
            temporary.unlink(missing_ok=True)
            return "H.264 conversion failed; the original clip was kept."

    @staticmethod
    def _format_time(seconds: float) -> str:
        minutes = int(seconds // 60)
        return f"{minutes:02d}:{seconds % 60:04.1f}"
