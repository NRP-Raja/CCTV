import sqlite3
from pathlib import Path

import cv2
import numpy as np
import pytest

from cctv.config import DetectionSettings
from cctv.events import EventState, EventStateMachine
from cctv.pipeline import VideoPipeline
from cctv.storage import EventRepository
from cctv.video import validate_video


def test_validate_video_rejects_missing(tmp_path):
    with pytest.raises(ValueError, match="does not exist"):
        validate_video(tmp_path / "missing.mp4")


def test_validate_video_rejects_wrong_extension(tmp_path):
    path = tmp_path / "file.txt"
    path.write_text("test")
    with pytest.raises(ValueError, match="Unsupported format"):
        validate_video(path)


def test_validate_synthetic_video(tmp_path):
    path = tmp_path / "motion.mp4"
    writer = cv2.VideoWriter(
        str(path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        10,
        (160, 120),
    )
    assert writer.isOpened()
    for index in range(20):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        cv2.rectangle(frame, (index * 3, 40), (20 + index * 3, 80), (255, 255, 255), -1)
        writer.write(frame)
    writer.release()

    info = validate_video(path)
    assert info.width == 160
    assert info.height == 120
    assert info.fps == 10


def test_event_state_transitions():
    state = EventStateMachine()
    assert state.state == EventState.IDLE
    assert not state.candidate(3)
    assert not state.candidate(3)
    assert state.candidate(3)
    assert state.state == EventState.RECORDING
    state.no_motion()
    assert state.state == EventState.POST_EVENT


def test_repository_persists_event(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    repository = EventRepository(db_path)
    event_id = repository.create_event("test.mp4", {"sensitivity": 24})
    clip_path = tmp_path / "event.mp4"
    clip_path.write_bytes(b"mp4")
    repository.finalise_event(
        event_id,
        clip_path,
        1.5,
        10,
        "saved",
        started_at="0.100",
        ended_at="1.600",
    )

    events = repository.list_events()
    assert len(events) == 1
    assert events[0]["id"] == event_id
    assert events[0]["status"] == "saved"
    assert events[0]["duration"] == 1.5


def test_pipeline_processes_synthetic_video(tmp_path):
    source = tmp_path / "source.mp4"
    writer = cv2.VideoWriter(
        str(source),
        cv2.VideoWriter_fourcc(*"mp4v"),
        10,
        (160, 120),
    )
    assert writer.isOpened()
    for index in range(35):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        if 5 <= index <= 20:
            cv2.rectangle(frame, (40, 35), (100, 90), (255, 255, 255), -1)
        writer.write(frame)
    writer.release()

    repository = EventRepository(tmp_path / "events.sqlite3")
    clips_dir = tmp_path / "clips"
    result = VideoPipeline(clips_dir, repository).process(
        source,
        DetectionSettings(
            sensitivity=20,
            min_area=500,
            persistence_frames=2,
            quiet_seconds=0.5,
        ),
    )

    assert result.status in ("completed", "cancelled")
    assert result.frames_processed == 35
    assert result.error is None
