import logging
import math
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from cctv.alerts import AlertSink, SimulatedAlertSink
from cctv.categories import classify_movement
from cctv.config import DetectionSettings
from cctv.events import EventState, EventStateMachine
from cctv.motion import MotionDetector
from cctv.recorder import BufferedFrame, EventRecorder, RecordedEvent
from cctv.storage import EventRepository
from cctv.video import FileFrameSource, FrameSource
from cctv.zones import draw_zone_outlines


@dataclass
class PipelineSnapshot:
    processed: int = 0
    total_frames: int = 0
    source_seconds: float = 0.0
    phase: str = "idle"
    frame: np.ndarray | None = None
    light_on: bool = False
    event_count: int = 0
    elapsed_seconds: float = 0.0
    dropped_frames: int = 0


class PipelineProgress:
    def __init__(self):
        self._lock = threading.Lock()
        self._snapshot = PipelineSnapshot()

    def update(self, snapshot: PipelineSnapshot) -> None:
        with self._lock:
            self._snapshot = PipelineSnapshot(
                processed=snapshot.processed,
                total_frames=snapshot.total_frames,
                source_seconds=snapshot.source_seconds,
                phase=snapshot.phase,
                frame=snapshot.frame.copy() if snapshot.frame is not None else None,
                light_on=snapshot.light_on,
                event_count=snapshot.event_count,
                elapsed_seconds=snapshot.elapsed_seconds,
                dropped_frames=snapshot.dropped_frames,
            )

    def snapshot(self) -> PipelineSnapshot:
        with self._lock:
            item = self._snapshot
            return PipelineSnapshot(
                processed=item.processed,
                total_frames=item.total_frames,
                source_seconds=item.source_seconds,
                phase=item.phase,
                frame=item.frame.copy() if item.frame is not None else None,
                light_on=item.light_on,
                event_count=item.event_count,
                elapsed_seconds=item.elapsed_seconds,
                dropped_frames=item.dropped_frames,
            )


@dataclass
class PipelineResult:
    status: str
    event_ids: list[str]
    clip_paths: list[Path]
    frames_processed: int
    detections: int
    error: str | None = None
    events: list[RecordedEvent] = field(default_factory=list)


class VideoPipeline:
    def __init__(
        self,
        clips_dir: Path,
        repository: EventRepository,
        alerts: AlertSink | None = None,
        on_preview: Callable[[object, int, int], None] | None = None,
    ):
        self.clips_dir = clips_dir.resolve()
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.repository = repository
        self.alerts = alerts or SimulatedAlertSink(
            repository, repository.db_path.parent / "alerts.log", away_mode=False
        )
        self.on_preview = on_preview

    def process(
        self,
        source: Path | FrameSource,
        settings: DetectionSettings,
        cancel_check: Callable[[], bool] | None = None,
        progress: PipelineProgress | None = None,
        away_mode: bool = False,
        source_label: str | None = None,
    ) -> PipelineResult:
        try:
            source_label = source_label or (source.name if isinstance(source, Path) else "video")
            frame_source = FileFrameSource(source) if isinstance(source, Path) else source
        except (OSError, ValueError) as exc:
            return PipelineResult("failed", [], [], 0, 0, str(exc))
        alerts = SimulatedAlertSink(
            self.repository,
            self.repository.db_path.parent / "alerts.log",
            away_mode=away_mode,
        )
        run = _PipelineRun(
            self.clips_dir,
            self.repository,
            frame_source,
            source_label,
            settings,
            alerts,
            cancel_check,
            progress,
            self.on_preview,
        )
        return run.execute()


class _PipelineRun:
    def __init__(
        self,
        clips_dir: Path,
        repository: EventRepository,
        source: FrameSource,
        source_label: str,
        settings: DetectionSettings,
        alerts: SimulatedAlertSink,
        cancel_check: Callable[[], bool] | None,
        progress: PipelineProgress | None,
        on_preview: Callable[[object, int, int], None] | None,
    ):
        self.clips_dir = clips_dir
        self.repository = repository
        self.source = source
        self.source_label = source_label
        self.settings = settings
        self.alerts = alerts
        self.cancel_check = cancel_check or (lambda: False)
        self.progress = progress
        self.on_preview = on_preview
        self.detector = MotionDetector(settings)
        self.machine = EventStateMachine()
        fps_unavailable = not math.isfinite(source.info.fps) or not 0 < source.info.fps < 1000
        fps = 25.0 if fps_unavailable else source.info.fps
        self.fps = fps
        self.source_duration = source.info.frame_count / fps if source.info.frame_count > 0 else 0
        self.analysis_id = str(uuid.uuid4())
        self.timing_estimated = source.info.fps_estimated or fps_unavailable
        self.buffer = deque(maxlen=max(1, round(fps * settings.pre_roll_seconds)))
        self.recorder: EventRecorder | None = None
        self.events: list[RecordedEvent] = []
        self.frames_processed = 0
        self.detections = 0
        self.quiet_frames = 0
        self.error: str | None = None
        self.started_monotonic = time.monotonic()
        self.last_preview: np.ndarray | None = None

    def execute(self) -> PipelineResult:
        status = "completed"
        try:
            while True:
                if self.cancel_check():
                    status = "cancelled"
                    self._finish_event("cancelled", "Processing cancelled by user.")
                    break
                ok, frame = self.source.read()
                if not ok:
                    if getattr(self.source, "is_live", False):
                        if self.cancel_check():
                            status = "cancelled"
                            self._finish_event("cancelled", "Monitoring stopped by user.")
                        else:
                            status = "failed"
                            self.error = (
                                getattr(self.source, "error", None)
                                or "The camera stopped producing frames."
                            )
                            if self.recorder:
                                self._finish_event("cancelled", self.error)
                    break
                self._process_frame(frame)
            if self.recorder:
                self._finish_event("saved")
            if status == "completed" and self.cancel_check():
                status = "cancelled"
        except Exception as exc:
            logging.getLogger("cctv.pipeline").exception("Video processing failed")
            self.error = str(exc)
            status = "failed"
            if self.recorder:
                self._finish_event("failed", self.error)
        finally:
            self.source.close()
            self._publish_progress(None, status)
        return self._result(status)

    def _process_frame(self, frame: np.ndarray) -> None:
        frame_number = self.frames_processed
        result = self.detector.detect(frame)
        buffered = BufferedFrame(frame.copy(), frame_number, result.detected, result.contours)
        if self.recorder is None:
            self.buffer.append(buffered)

        if result.detected:
            self.detections += 1
            self.quiet_frames = 0
            confirmed = self.machine.candidate(self.settings.persistence_frames)
            if confirmed and self.recorder is None:
                self._start_event(frame, result.contours, result.zone)
            elif self.recorder is not None:
                self.recorder.write(frame, frame_number, True, result.contours)
        else:
            self.machine.no_motion()
            if self.recorder is not None:
                self.recorder.write(frame, frame_number, False)
                if self.machine.state == EventState.POST_EVENT:
                    self.quiet_frames += 1
                if self.quiet_frames >= self.settings.quiet_seconds * self.fps:
                    self.machine.finalise()
                    self._finish_event("saved")
                    self.machine = EventStateMachine()
                    self.quiet_frames = 0
                    self.buffer.clear()

        self.alerts.advance(frame_number / self.fps)
        self.frames_processed += 1
        if self.on_preview and self.frames_processed % max(1, int(self.fps // 10)) == 0:
            self.on_preview(frame, self.frames_processed, int(self.frames_processed / self.fps))
        self._publish_progress(frame, "recording" if self.recorder else "analysing")

    def _start_event(self, frame, contours, zone) -> None:
        category = classify_movement(contours, frame.shape)
        recorder = EventRecorder(
            self.clips_dir,
            self.repository,
            self.alerts,
            self.fps,
            self.source.info.width,
            self.source.info.height,
            self.source_label,
            self.source_duration,
            self.settings,
            category,
            zone or ("Whole frame" if not self.settings.zones else "Outside monitored zones"),
            analysis_id=self.analysis_id,
            timing_estimated=self.timing_estimated,
        )
        self.recorder = recorder
        recorder.start(list(self.buffer))
        self.buffer.clear()

    def _finish_event(self, status: str, error: str | None = None) -> None:
        if self.recorder is None:
            return
        self._publish_progress(None, "saving")
        recorded = self.recorder.finish(
            status, error, on_finalise=lambda: self._publish_progress(None, "finalising")
        )
        if recorded:
            self.events.append(recorded)
        self.recorder = None

    def _publish_progress(self, frame, phase: str) -> None:
        if self.progress:
            preview = frame.copy() if frame is not None else None
            if preview is not None:
                draw_zone_outlines(preview, self.settings.zones)
                cv2.putText(
                    preview,
                    f"{phase.title()}  {self.frames_processed / self.fps:05.1f}s",
                    (12, 32),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                self.last_preview = preview
            self.progress.update(
                PipelineSnapshot(
                    processed=self.frames_processed,
                    total_frames=self.source.info.frame_count,
                    source_seconds=self.frames_processed / self.fps,
                    phase=phase,
                    frame=self.last_preview,
                    light_on=self.alerts.light_on,
                    event_count=len(self.events),
                    elapsed_seconds=time.monotonic() - self.started_monotonic,
                    dropped_frames=getattr(self.source, "dropped_frames", 0),
                )
            )

    def _result(self, status: str) -> PipelineResult:
        return PipelineResult(
            status=status,
            event_ids=[item.event_id for item in self.events],
            clip_paths=[
                item.clip_path
                for item in self.events
                if item.status in {"saved", "cancelled"} and item.clip_path.is_file()
            ],
            frames_processed=self.frames_processed,
            detections=self.detections,
            error=self.error,
            events=self.events,
        )
