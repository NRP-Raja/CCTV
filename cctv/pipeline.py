import cv2
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from cctv.config import DetectionSettings
from cctv.events import EventState, EventStateMachine
from cctv.motion import MotionDetector
from cctv.storage import EventRepository


@dataclass
class PipelineResult:
    status: str
    event_ids: list[str]
    clip_paths: list[Path]
    frames_processed: int
    detections: int
    error: str | None = None


class VideoPipeline:
    def __init__(
        self,
        clips_dir: Path,
        repository: EventRepository,
        on_preview: Callable[[object, int, int], None] | None = None,
    ):
        self.clips_dir = clips_dir.resolve()
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.repository = repository
        self.on_preview = on_preview

    def process(
        self,
        source_path: Path,
        settings: DetectionSettings,
        cancel_check: Callable[[], bool] | None = None,
    ) -> PipelineResult:
        source_path = source_path.resolve()
        capture = cv2.VideoCapture(str(source_path))
        writer = None
        detector = MotionDetector(settings)
        event_state = EventStateMachine()
        event_ids: list[str] = []
        clip_paths: list[Path] = []
        event_id = None
        clip_path = None
        frames_processed = 0
        detections = 0
        quiet_frames = 0
        started_frame = None
        ended_frame = None

        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if fps <= 0 or fps >= 1000:
            fps = 25.0
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))

        def save_current(status: str = "saved", error: str | None = None) -> None:
            nonlocal writer, event_id, clip_path, started_frame, ended_frame
            if writer is not None:
                writer.release()
                writer = None
            if event_id and clip_path:
                duration = (
                    max(0.0, (ended_frame - started_frame) / fps)
                    if started_frame is not None and ended_frame is not None
                    else 0.0
                )
                self.repository.finalise_event(
                    event_id,
                    clip_path,
                    duration,
                    detections,
                    status,
                    error_message=error,
                    started_at=f"{started_frame / fps:.3f}" if started_frame is not None else None,
                    ended_at=f"{ended_frame / fps:.3f}" if ended_frame is not None else None,
                )
                if status == "saved":
                    clip_paths.append(clip_path)
                event_ids.append(event_id)
            event_id = None
            clip_path = None
            started_frame = None
            ended_frame = None

        try:
            if not capture.isOpened():
                return PipelineResult("failed", [], [], 0, 0, "Could not open the video.")

            while True:
                if cancel_check and cancel_check():
                    event_state.cancel()
                    save_current("cancelled", "Processing cancelled by user.")
                    return PipelineResult(
                        "cancelled",
                        event_ids,
                        clip_paths,
                        frames_processed,
                        detections,
                    )

                ok, frame = capture.read()
                if not ok:
                    break

                result = detector.detect(frame)
                timestamp_seconds = frames_processed / fps
                timestamp = f"{int(timestamp_seconds // 60):02d}:{timestamp_seconds % 60:04.1f}"

                if result.detected:
                    detections += 1
                    quiet_frames = 0
                    if event_state.candidate(settings.persistence_frames):
                        if writer is None:
                            event_id = self.repository.create_event(source_path.name, settings.to_dict())
                            clip_name = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}.mp4"
                            clip_path = self.clips_dir / clip_name
                            writer = cv2.VideoWriter(
                                str(clip_path),
                                cv2.VideoWriter_fourcc(*"mp4v"),
                                fps,
                                (width, height),
                            )
                            if not writer.isOpened():
                                writer.release()
                                writer = None
                                event_state.fail()
                                raise RuntimeError("OpenCV could not create a playable MP4 writer.")
                            started_frame = frames_processed
                else:
                    event_state.no_motion()
                    if event_state.state == EventState.POST_EVENT:
                        quiet_frames += 1

                if writer is not None:
                    for contour in result.contours:
                        x, y, w, h = cv2.boundingRect(contour)
                        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 220, 0), 2)
                    cv2.putText(
                        frame,
                        f"Motion  {timestamp}",
                        (12, 32),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.75,
                        (0, 220, 0),
                        2,
                    )
                    writer.write(frame)
                    ended_frame = frames_processed

                    if quiet_frames >= settings.quiet_seconds * fps:
                        event_state.finalise()
                        save_current("saved")
                        event_state.save()
                        detector.reset()
                        event_state = EventStateMachine()
                        quiet_frames = 0

                frames_processed += 1
                if self.on_preview and frames_processed % max(1, int(fps // 10)) == 0:
                    self.on_preview(frame, frames_processed, int(frames_processed / fps))

            if writer is not None:
                event_state.finalise()
                save_current("saved")

            return PipelineResult("completed", event_ids, clip_paths, frames_processed, detections)
        except Exception as exc:
            if writer is not None:
                writer.release()
            if event_id:
                self.repository.finalise_event(
                    event_id,
                    clip_path or self.clips_dir / "failed.mp4",
                    frames_processed / fps,
                    detections,
                    "failed",
                    error_message=str(exc),
                )
                event_ids.append(event_id)
            return PipelineResult("failed", event_ids, clip_paths, frames_processed, detections, str(exc))
        finally:
            capture.release()
