import sqlite3
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

from cctv.categories import classify_movement
from cctv.config import DetectionSettings, MotionZone
from cctv.events import EventState, EventStateMachine
from cctv.motion import MotionDetector
import cctv.pipeline as pipeline_module
from cctv.pipeline import PipelineProgress, VideoPipeline
from cctv.recorder import EventRecorder
from cctv.storage import EventRepository
from cctv.ui_helpers import source_clip_ranges
from cctv.video import validate_video


FPS = 10
SIZE = (160, 120)


def write_video(path: Path, event_windows=(), fps: int = FPS, frames: int = 100, contrast: int = 230):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, SIZE)
    assert writer.isOpened()
    for frame_number in range(frames):
        frame = np.zeros((SIZE[1], SIZE[0], 3), dtype=np.uint8)
        for start, end in event_windows:
            if start <= frame_number < end:
                x = 10 + ((frame_number - start) * 4) % 90
                cv2.rectangle(frame, (x, 30), (x + 29, 74), (contrast, contrast, contrast), -1)
        writer.write(frame)
    writer.release()


def process_video(path: Path, tmp_path: Path, **settings_overrides):
    repository = EventRepository(tmp_path / "events.sqlite3")
    values = dict(
        sensitivity=5,
        min_area_pct=0.4,
        persistence_frames=3,
        quiet_seconds=0.5,
        pre_roll_seconds=1.0,
    )
    values.update(settings_overrides)
    settings = DetectionSettings(**values)
    result = VideoPipeline(tmp_path / "clips", repository).process(path, settings)
    return result, repository


def test_validate_video_rejects_missing(tmp_path):
    with pytest.raises(ValueError, match="does not exist"):
        validate_video(tmp_path / "missing.mp4")


def test_validate_video_rejects_wrong_extension(tmp_path):
    path = tmp_path / "file.txt"
    path.write_text("test")
    with pytest.raises(ValueError, match="Unsupported format"):
        validate_video(path)


def test_validate_video_rejects_empty_and_over_limit_files(tmp_path):
    path = tmp_path / "invalid.mp4"
    path.touch()
    with pytest.raises(ValueError, match="empty"):
        validate_video(path)
    path.write_bytes(b"1234")
    with pytest.raises(ValueError, match="upload limit"):
        validate_video(path, max_bytes=3)


def test_validate_synthetic_video(tmp_path):
    path = tmp_path / "motion.mp4"
    write_video(path, [(5, 25)], frames=30)
    info = validate_video(path)
    assert info.width == SIZE[0]
    assert info.height == SIZE[1]
    assert info.fps == FPS


def test_settings_validate_ranges_and_sensitivity_mapping():
    with pytest.raises(ValueError, match="Sensitivity"):
        DetectionSettings(sensitivity=11)
    assert DetectionSettings(sensitivity=10).var_threshold < DetectionSettings(sensitivity=1).var_threshold


def test_event_state_transitions():
    state = EventStateMachine()
    assert state.state == EventState.IDLE
    assert not state.candidate(3)
    assert not state.candidate(3)
    assert state.candidate(3)
    assert state.state == EventState.RECORDING
    state.no_motion()
    assert state.state == EventState.POST_EVENT


def test_zone_mask_ignores_motion_outside_included_zone():
    zone = MotionZone("Front door", 0, 0, 45, 100, "include")
    detector = MotionDetector(DetectionSettings(zones=(zone,), min_area_pct=0.4))
    background = np.zeros((120, 160, 3), dtype=np.uint8)
    detector.detect(background)
    outside = background.copy()
    cv2.rectangle(outside, (100, 30), (130, 75), (255, 255, 255), -1)
    result = detector.detect(outside)
    assert not result.detected
    assert not np.any(result.mask[:, 72:])


def test_movement_classifier_returns_categories_and_unknown():
    human = np.zeros((120, 160), dtype=np.uint8)
    cv2.rectangle(human, (30, 20), (60, 100), 255, -1)
    human_contours, _ = cv2.findContours(human, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    assert classify_movement(human_contours, (120, 160, 3)) == "human"

    vehicle = np.zeros((120, 160), dtype=np.uint8)
    cv2.rectangle(vehicle, (20, 50), (120, 85), 255, -1)
    vehicle_contours, _ = cv2.findContours(vehicle, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    assert classify_movement(vehicle_contours, (120, 160, 3)) == "vehicle"
    assert classify_movement((), (120, 160, 3)) == "unknown"


def test_repository_persists_event_with_float_times(tmp_path):
    repository = EventRepository(tmp_path / "test.sqlite3")
    event_id = repository.create_event(
        "test.mp4", {"sensitivity": 5}, source_duration=10, pre_roll_seconds=2
    )
    clip_path = tmp_path / "clips" / "event.mp4"
    clip_path.parent.mkdir()
    clip_path.write_bytes(b"mp4")
    repository.finalise_event(
        event_id, clip_path, 1.5, 10, "saved", started_at=0.1, ended_at=1.6
    )

    event = repository.list_events()[0]
    assert event["id"] == event_id
    assert event["status"] == "saved"
    assert event["duration"] == 1.5
    assert event["started_at"] == pytest.approx(0.1)
    assert event["clip_path"] == "clips/event.mp4"


def test_repository_migrates_legacy_text_timestamps(tmp_path):
    db_path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE events (
                id TEXT PRIMARY KEY, source_label TEXT NOT NULL, started_at TEXT,
                ended_at TEXT, created_at TEXT NOT NULL, duration REAL NOT NULL DEFAULT 0,
                detection_count INTEGER NOT NULL DEFAULT 0, clip_path TEXT,
                status TEXT NOT NULL, settings_json TEXT NOT NULL,
                settings_version TEXT NOT NULL, error_message TEXT
            )
            """
        )
        connection.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("event-1", "legacy.mp4", "1.25", "3.5", "2026-11-30T10:00:00+00:00",
             2.25, 4, None, "saved", "{}", "1.0", None),
        )

    EventRepository(db_path)
    with sqlite3.connect(db_path) as connection:
        columns = {row[1]: row[2] for row in connection.execute("PRAGMA table_info(events)")}
        row = connection.execute("SELECT started_at, ended_at FROM events WHERE id='event-1'").fetchone()
        version = connection.execute("PRAGMA user_version").fetchone()[0]
    assert columns["started_at"] == "REAL"
    assert row == (1.25, 3.5)
    assert version == 4
    event = EventRepository(db_path).list_events()[0]
    assert event["analysis_id"] is None
    assert event["timing_estimated"] is None


def test_repository_upgrades_v3_without_guessing_run_identity(tmp_path):
    db_path = tmp_path / "v3.sqlite3"
    repository = EventRepository(db_path)
    event_id = repository.create_event("same.mp4", {}, 10.0, 0)
    repository.finalise_event(event_id, None, 1, 2, "failed", started_at=2, ended_at=3)
    with sqlite3.connect(db_path) as connection:
        connection.execute("ALTER TABLE events DROP COLUMN analysis_id")
        connection.execute("ALTER TABLE events DROP COLUMN timing_estimated")
        connection.execute("PRAGMA user_version=3")
    event = EventRepository(db_path).list_events()[0]
    assert event["id"] == event_id
    assert event["started_at"] == 2
    assert event["analysis_id"] is None
    assert event["timing_estimated"] is None


def test_source_timeline_uses_only_valid_ranges_from_the_same_run():
    selected = {
        "id": "one", "analysis_id": "run-one", "timing_estimated": 0,
        "source_duration": 10.0, "started_at": 1.0, "ended_at": 3.0, "status": "saved",
    }
    other = {**selected, "id": "two", "started_at": 4.0, "ended_at": 5.0}
    point = {**selected, "id": "point", "started_at": 6.0, "ended_at": 6.0}
    different_run = {**selected, "id": "three", "analysis_id": "run-two"}
    invalid = {**selected, "id": "bad", "ended_at": 11.0}
    duration, ranges = source_clip_ranges([selected, other, point, different_run, invalid], selected)
    assert duration == 10.0
    assert [(item["event"], item["selection"]) for item in ranges] == [
        ("one", "Selected"), ("two", "Other"), ("point", "Other")
    ]
    assert source_clip_ranges([selected], {**selected, "analysis_id": None}) is None
    assert source_clip_ranges([selected], {**selected, "timing_estimated": None}) is None
    assert source_clip_ranges([selected], {**selected, "timing_estimated": 1}) is None


def test_pipeline_saves_playable_annotated_clip_and_metadata(tmp_path):
    source = tmp_path / "source.mp4"
    write_video(source, [(10, 30)], frames=60)
    result, repository = process_video(source, tmp_path)

    assert result.status == "completed"
    assert len(result.clip_paths) == 1
    clip = result.clip_paths[0]
    capture = cv2.VideoCapture(str(clip))
    try:
        ok, frame = capture.read()
        assert capture.isOpened() and ok
        assert capture.get(cv2.CAP_PROP_FRAME_COUNT) > 0
        green_annotation = False
        while ok:
            green_annotation |= bool(
                np.any(
                    (frame[:, :, 1] > 150)
                    & (frame[:, :, 1] > frame[:, :, 2] * 1.5)
                )
            )
            ok, frame = capture.read()
        assert green_annotation
    finally:
        capture.release()

    event = repository.list_events()[0]
    assert event["status"] == "saved"
    assert event["clip_path"] == clip.relative_to(tmp_path).as_posix()
    assert event["duration"] > 0
    assert event["category"] == "human"
    assert event["warning_message"] is None
    assert clip.with_suffix(".json").is_file()


def test_two_events_have_independent_detection_counts(tmp_path):
    source = tmp_path / "two-events.mp4"
    write_video(source, [(10, 28), (55, 73)], frames=100)
    result, repository = process_video(source, tmp_path)
    events = sorted(repository.list_events(), key=lambda event: event["started_at"])

    assert result.status == "completed"
    assert len(result.clip_paths) == 2
    assert len(events) == 2
    assert events[0]["analysis_id"] == events[1]["analysis_id"]
    assert events[0]["analysis_id"] is not None
    assert events[0]["timing_estimated"] == 0
    assert events[0]["detection_count"] == events[1]["detection_count"]
    assert result.detections >= sum(event["detection_count"] for event in events)


def test_separate_analyses_of_same_filename_have_different_run_ids(tmp_path):
    source = tmp_path / "source.mp4"
    write_video(source, [(10, 30)], frames=60)
    first, repository = process_video(source, tmp_path)
    second, repository = process_video(source, tmp_path)
    assert first.status == second.status == "completed"
    events = repository.list_events()
    assert len(events) == 2
    assert events[0]["source_label"] == events[1]["source_label"]
    assert events[0]["analysis_id"] != events[1]["analysis_id"]


@pytest.mark.parametrize(
    ("fps", "estimated"), [(10.0, True), (0.0, False), (float("nan"), False)]
)
def test_pipeline_persists_estimated_timing(tmp_path, monkeypatch, fps, estimated):
    source = tmp_path / "source.mp4"
    write_video(source, [(10, 30)], frames=60)
    original = pipeline_module.FileFrameSource

    def estimated_source(path):
        frame_source = original(path)
        frame_source.info = replace(frame_source.info, fps=fps, fps_estimated=estimated)
        return frame_source

    monkeypatch.setattr(pipeline_module, "FileFrameSource", estimated_source)
    result, repository = process_video(source, tmp_path)
    assert result.status == "completed"
    event = repository.list_events()[0]
    assert event["timing_estimated"] == 1
    assert source_clip_ranges([event], event) is None


def test_clip_includes_preroll_before_first_motion(tmp_path):
    source = tmp_path / "preroll.mp4"
    write_video(source, [(20, 40)], frames=70)
    result, repository = process_video(source, tmp_path, pre_roll_seconds=1.0)
    event = repository.list_events()[0]

    assert result.clip_paths
    assert event["started_at"] <= 2.0
    assert event["pre_roll_seconds"] == 1.0


def test_sensitivity_increase_does_not_reduce_faint_motion(tmp_path):
    source = tmp_path / "faint.mp4"
    write_video(source, [(10, 35)], frames=70, contrast=24)
    counts = []
    for sensitivity in (1, 5, 10):
        result, _ = process_video(
            source,
            tmp_path / f"sensitivity-{sensitivity}",
            sensitivity=sensitivity,
        )
        counts.append(result.detections)
    assert counts == sorted(counts)


def test_zone_accepts_motion_inside_and_ignores_outside(tmp_path):
    outside_source = tmp_path / "outside.mp4"
    write_video(outside_source, [(10, 30)], frames=60)
    outside_zone = MotionZone("Door", 0, 0, 5, 100, "include")
    outside, _ = process_video(outside_source, tmp_path / "outside", zones=(outside_zone,))
    assert not outside.clip_paths

    inside_source = tmp_path / "inside.mp4"
    write_video(inside_source, [(10, 30)], frames=60)
    inside_zone = MotionZone("Door", 0, 0, 50, 100, "include")
    inside, repository = process_video(inside_source, tmp_path / "inside", zones=(inside_zone,))
    assert len(inside.clip_paths) == 1
    assert repository.list_events()[0]["zone"] == "Door"


def test_cancel_saves_open_clip_as_cancelled(tmp_path):
    source = tmp_path / "cancel.mp4"
    write_video(source, [(5, 80)], frames=100)
    repository = EventRepository(tmp_path / "cancel.sqlite3")
    checks = 0

    def cancel_after_motion():
        nonlocal checks
        checks += 1
        return checks >= 20

    result = VideoPipeline(tmp_path / "cancel-clips", repository).process(
        source,
        DetectionSettings(
            sensitivity=5,
            min_area_pct=0.4,
            persistence_frames=2,
            quiet_seconds=1.0,
            pre_roll_seconds=0.5,
        ),
        cancel_check=cancel_after_motion,
        progress=PipelineProgress(),
    )
    event = repository.list_events()[0]
    assert result.status == "cancelled"
    assert event["status"] == "cancelled"
    assert event["clip_path"]
    assert (tmp_path / event["clip_path"]).is_file()


def test_progress_reports_finalisation_and_keeps_last_frame(tmp_path):
    source = tmp_path / "progress.mp4"
    write_video(source, [(5, 25)], frames=40)
    repository = EventRepository(tmp_path / "progress.sqlite3")

    class ObservedProgress(PipelineProgress):
        def __init__(self):
            super().__init__()
            self.phases = []

        def update(self, snapshot):
            self.phases.append(snapshot.phase)
            super().update(snapshot)

    progress = ObservedProgress()
    result = VideoPipeline(tmp_path / "clips", repository).process(
        source,
        DetectionSettings(persistence_frames=2, quiet_seconds=0.5),
        progress=progress,
        source_label="original.mp4",
    )

    snapshot = progress.snapshot()
    assert result.status == "completed"
    assert "saving" in progress.phases
    assert "finalising" in progress.phases
    assert snapshot.phase == "completed"
    assert snapshot.frame is not None
    assert snapshot.event_count == len(result.events)
    assert repository.list_events()[0]["source_label"] == "original.mp4"


def test_cancel_progress_is_not_reported_as_complete(tmp_path):
    source = tmp_path / "cancel-progress.mp4"
    write_video(source, [(5, 25)], frames=40)
    repository = EventRepository(tmp_path / "cancel-progress.sqlite3")
    progress = PipelineProgress()
    checks = 0

    def cancel():
        nonlocal checks
        checks += 1
        return checks >= 15

    result = VideoPipeline(tmp_path / "clips", repository).process(
        source,
        DetectionSettings(persistence_frames=2),
        cancel_check=cancel,
        progress=progress,
    )

    assert result.status == "cancelled"
    assert progress.snapshot().phase == "cancelled"
    assert progress.snapshot().frame is not None


def test_cancel_during_eof_finalisation_keeps_saved_clip(tmp_path):
    source = tmp_path / "cancel-finalising.mp4"
    write_video(source, [(5, 40)], frames=40)
    repository = EventRepository(tmp_path / "cancel-finalising.sqlite3")
    cancelled = False

    class CancellingProgress(PipelineProgress):
        def update(self, snapshot):
            nonlocal cancelled
            super().update(snapshot)
            if snapshot.phase == "finalising":
                assert snapshot.processed == 40
                cancelled = True

    progress = CancellingProgress()
    result = VideoPipeline(tmp_path / "clips", repository).process(
        source,
        DetectionSettings(persistence_frames=2, quiet_seconds=10),
        cancel_check=lambda: cancelled,
        progress=progress,
    )

    assert cancelled
    assert result.status == "cancelled"
    assert progress.snapshot().phase == "cancelled"
    assert len(result.events) == 1
    assert result.events[0].status == "saved"
    assert repository.list_events()[0]["status"] == "saved"
    assert len(result.clip_paths) == 1
    assert result.clip_paths[0].is_file()


def test_failed_event_start_releases_writer_and_marks_event_failed(tmp_path, monkeypatch):
    source = tmp_path / "start-failure.mp4"
    write_video(source, [(5, 25)], frames=40)
    repository = EventRepository(tmp_path / "failure.sqlite3")
    original_start = EventRecorder.start
    recorder = None

    def fail_after_writer_opens(self, pre_roll):
        nonlocal recorder
        recorder = self
        original_start(self, pre_roll)
        raise RuntimeError("Synthetic event start failure")

    monkeypatch.setattr(EventRecorder, "start", fail_after_writer_opens)
    result = VideoPipeline(tmp_path / "clips", repository).process(
        source, DetectionSettings(persistence_frames=2)
    )

    assert result.status == "failed"
    assert recorder is not None and recorder.writer is None
    assert repository.list_events()[0]["status"] == "failed"
    assert not list((tmp_path / "clips").glob("*.mp4"))


def test_validation_marks_invalid_fps_as_estimated(tmp_path, monkeypatch):
    source = tmp_path / "unknown-fps.mp4"
    source.write_bytes(b"test")

    class Capture:
        def __init__(self, path):
            pass

        def isOpened(self):
            return True

        def read(self):
            return True, np.zeros((120, 160, 3), dtype=np.uint8)

        def get(self, prop):
            return {
                cv2.CAP_PROP_FRAME_WIDTH: 160,
                cv2.CAP_PROP_FRAME_HEIGHT: 120,
                cv2.CAP_PROP_FPS: float("nan"),
                cv2.CAP_PROP_FRAME_COUNT: 40,
            }[prop]

        def release(self):
            pass

    monkeypatch.setattr(cv2, "VideoCapture", Capture)
    info = validate_video(source)
    assert info.fps == 25.0
    assert info.fps_estimated
