from concurrent.futures import Future
from pathlib import Path
import threading
from types import SimpleNamespace

import cv2
import numpy as np
from streamlit.testing.v1 import AppTest

import cctv.ui_helpers as ui_helpers
from cctv.pipeline import PipelineProgress, PipelineSnapshot
from cctv.storage import EventRepository
from cctv.video import VideoInfo


def test_streamlit_pages_load_without_exceptions(tmp_path, monkeypatch):
    project_dir = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("CCTV_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(str(project_dir / "app.py"), default_timeout=20).run()
    assert not app.exception

    for page in (
        "app_pages/events.py",
        "app_pages/live.py",
        "app_pages/zones.py",
        "app_pages/help.py",
        "app_pages/analyse.py",
    ):
        app.switch_page(page).run()
        assert not app.exception, page


def test_completed_analysis_job_shows_idle_status(tmp_path, monkeypatch):
    project_dir = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("CCTV_DATA_DIR", str(tmp_path / "completed-job-data"))
    app = AppTest.from_file(str(project_dir / "app.py"), default_timeout=20).run()

    future = Future()
    future.set_result(None)
    app.session_state["analysis_job"] = {
        "future": future,
        "progress": PipelineProgress(),
        "reported": True,
    }
    app.run()

    assert any("Idle" in item.value for item in app.sidebar.markdown)


def test_live_page_does_not_open_camera_until_start_and_reports_open_failure(
    tmp_path, monkeypatch
):
    camera_attempts = []

    def unavailable_camera(device_index):
        camera_attempts.append(device_index)
        raise ValueError("Synthetic camera unavailable.")

    monkeypatch.setattr("cctv.video.CameraFrameSource", unavailable_camera)
    app = _isolated_app(tmp_path, monkeypatch)
    app.switch_page("app_pages/live.py").run()

    assert not app.exception
    assert camera_attempts == []
    start = next(button for button in app.button if button.label == "Start monitoring")
    start.click().run()
    job = app.session_state["live_monitor_job"]
    job["future"].result(timeout=10)
    app.run()

    assert not app.exception
    assert camera_attempts == [0]
    assert any("Synthetic camera unavailable." in item.value for item in app.error)


def test_live_monitor_stops_when_navigating_to_another_page(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    cancel = threading.Event()
    app.session_state["live_monitor_job"] = {
        "future": Future(),
        "cancel": cancel,
    }

    app.switch_page("app_pages/events.py").run()

    assert cancel.is_set()


def _isolated_app(tmp_path, monkeypatch):
    project_dir = Path(__file__).resolve().parents[1]
    repo = EventRepository(tmp_path / "app.sqlite3")
    monkeypatch.setattr(ui_helpers, "get_repository", lambda: repo)
    monkeypatch.setattr(ui_helpers, "DATA_DIR", tmp_path)
    monkeypatch.setattr(ui_helpers, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(ui_helpers, "CLIPS_DIR", tmp_path / "clips")
    return AppTest.from_file(str(project_dir / "app.py"), default_timeout=20).run()


def _saved_event(repo, tmp_path, name, category, analysis_id="run-one"):
    clips = tmp_path / "clips"
    clips.mkdir(exist_ok=True)
    clip = clips / name
    clip.write_bytes(b"synthetic clip")
    event_id = repo.create_event(
        "source.mp4", {}, 10.0, 0.0, category=category,
        analysis_id=analysis_id, timing_estimated=False,
    )
    repo.finalise_event(event_id, clip, 2.0, 3, "saved", started_at=1.0, ended_at=3.0)
    return event_id, clip


def test_events_selection_filters_and_missing_clip(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    repo = ui_helpers.get_repository()
    first, clip = _saved_event(repo, tmp_path, "one.mp4", "human")
    second, _ = _saved_event(repo, tmp_path, "two.mp4", "vehicle")
    app.switch_page("app_pages/events.py").run()
    assert not app.exception
    next(button for button in app.button if button.key == f"select_event_{first}").click().run()
    assert app.session_state["selected_event_id"] == first
    assert any(first in item.value for item in app.caption)
    assert app.get("vega_lite_chart")
    app.selectbox[0].select("Vehicle").run()
    assert app.session_state["selected_event_id"] is None
    assert not any(button.key == f"select_event_{first}" for button in app.button)
    next(button for button in app.button if button.key == f"select_event_{second}").click().run()
    assert app.session_state["selected_event_id"] == second
    app.selectbox[0].select("All").run()
    next(button for button in app.button if button.key == f"select_event_{first}").click().run()
    clip.unlink()
    app.run()
    assert any("missing or unavailable" in item.value for item in app.warning)
    assert not app.exception


def test_events_deletion_requires_confirmation_and_preserves_outside_files(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    repo = ui_helpers.get_repository()
    event_id, clip = _saved_event(repo, tmp_path, "one.mp4", "human")
    sidecar = clip.with_suffix(".json")
    sidecar.write_text("{}")
    app.switch_page("app_pages/events.py").run()
    next(button for button in app.button if button.key == f"select_event_{event_id}").click().run()
    delete = next(button for button in app.button if button.label == "Delete event")
    assert delete.disabled
    app.checkbox[0].check().run()
    next(button for button in app.button if button.label == "Delete event").click().run()
    assert not clip.exists()
    assert not sidecar.exists()
    assert repo.list_events() == []
    assert any(link.value == "Analyse a video" for link in app.page_link)

    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"keep")
    event_id = repo.create_event("other.mp4", {}, 10.0, 0.0)
    repo.finalise_event(event_id, outside, 2.0, 3, "saved", started_at=1.0, ended_at=3.0)
    app.run()
    next(button for button in app.button if button.key == f"select_event_{event_id}").click().run()
    assert any("missing or unavailable" in item.value for item in app.warning)
    app.checkbox[0].check().run()
    next(button for button in app.button if button.label == "Delete event").click().run()
    assert any("outside the clips directory" in item.value for item in app.error)
    assert outside.is_file()
    assert len(repo.list_events()) == 1


def test_events_status_filter_and_unavailable_metadata(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    repo = ui_helpers.get_repository()
    failed = repo.create_event("old.mp4", {}, 0, 0)
    repo.finalise_event(failed, None, 0, 0, "failed", error_message="Clip failed")
    cancelled = repo.create_event("old.mp4", {}, 0, 0)
    repo.finalise_event(cancelled, None, 0, 0, "cancelled", error_message="Clip cancelled")
    recording = repo.create_event("new.mp4", {}, 10, 0)
    app.switch_page("app_pages/events.py").run()

    app.selectbox[1].select("Failed").run()
    next(button for button in app.button if button.key == f"select_event_{failed}").click().run()
    assert any("Clip failed" in item.value for item in app.error)
    assert any("timeline unavailable" in item.value for item in app.caption)
    app.selectbox[1].select("Cancelled").run()
    assert app.session_state["selected_event_id"] is None
    next(button for button in app.button if button.key == f"select_event_{cancelled}").click().run()
    assert any("Clip cancelled" in item.value for item in app.warning)
    app.selectbox[1].select("Recording").run()
    next(button for button in app.button if button.key == f"select_event_{recording}").click().run()
    app.checkbox[0].check().run()
    assert next(button for button in app.button if button.label == "Delete event").disabled
    assert not app.exception


def _video_bytes(tmp_path, name, motion=True):
    path = tmp_path / name
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 120))
    assert writer.isOpened()
    for frame_number in range(40):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        if motion and 5 <= frame_number < 25:
            x = 10 + (frame_number - 5) * 4
            cv2.rectangle(frame, (x, 30), (x + 29, 74), (230, 230, 230), -1)
        writer.write(frame)
    writer.release()
    return path.read_bytes()


def test_single_upload_validation_result_reset_and_replacement(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    video = _video_bytes(tmp_path, "one.mp4")
    app.file_uploader[0].upload("one.mp4", video).run()
    app.session_state["analysis_validation"]["future"].result(timeout=20)
    app.run()
    assert not app.exception
    assert app.session_state["analysis_validation"]["info"] is not None
    assert not list((tmp_path / "uploads").iterdir())

    start = next(button for button in app.button if button.label == "Start analysis")
    start.click().run()
    job = app.session_state["analysis_job"]
    job["future"].result(timeout=30)
    app.run()
    assert not app.exception
    assert app.session_state["analysis_result"].status == "completed"
    assert app.get("vega_lite_chart")
    assert any(link.value == "Review saved events" for link in app.page_link)
    assert not list((tmp_path / "uploads").iterdir())
    app.run()
    assert app.session_state["analysis_job"]["future"] is job["future"]

    next(button for button in app.button if button.label == "Choose another video / reset").click().run()
    replacement = _video_bytes(tmp_path, "two.mp4", motion=False)
    app.file_uploader[0].upload("two.mp4", replacement).run()
    app.session_state["analysis_validation"]["future"].result(timeout=20)
    app.run()
    assert app.session_state["analysis_result"] is None
    assert app.session_state["analysis_job"] is None
    assert app.session_state["analysis_upload"].name == "two.mp4"
    next(button for button in app.button if button.label == "Start analysis").click().run()
    app.session_state["analysis_job"]["future"].result(timeout=30)
    app.run()
    assert app.session_state["analysis_result"].status == "completed"
    assert any("No motion found" in message.value for message in app.info)
    app.run()
    assert any("No motion found" in message.value for message in app.info)
    next(button for button in app.button if button.label == "Choose another video / reset").click().run()
    assert app.session_state["analysis_upload"] is None
    assert app.session_state["analysis_result"] is None


def test_active_job_cannot_be_restarted_or_reset_and_cancel_is_cooperative(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    future = Future()
    cancel = threading.Event()
    progress = PipelineProgress()
    progress.update(PipelineSnapshot(processed=10, total_frames=10, phase="finalising"))
    valid_future = Future()
    valid_future.set_result(None)
    app.session_state["analysis_upload"] = SimpleNamespace(name="video.mp4", size=1024)
    app.session_state["analysis_validation"] = {
        "future": valid_future,
        "reported": True,
        "info": VideoInfo(160, 120, 10, 100),
        "error": None,
    }
    app.session_state["analysis_job"] = {
        "future": future,
        "cancel": cancel,
        "progress": progress,
        "reported": False,
    }
    app.run()
    assert not app.exception
    assert not app.file_uploader
    assert next(button for button in app.button if button.label == "Start analysis").disabled
    assert next(button for button in app.button if button.label == "Choose another video / reset").disabled
    assert not app.progress
    assert any("Finalising" in caption.value for caption in app.caption)

    next(button for button in app.button if button.label == "Cancel").click().run()
    assert cancel.is_set()
    assert app.session_state["analysis_job"]["future"] is future


def test_frame_progress_does_not_round_to_complete_before_finalising(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    future = Future()
    progress = PipelineProgress()
    progress.update(PipelineSnapshot(processed=999, total_frames=1000, phase="analysing"))
    app.session_state["analysis_job"] = {
        "future": future,
        "cancel": threading.Event(),
        "progress": progress,
        "reported": False,
    }
    app.run()
    assert not app.exception
    assert app.progress[0].value == 99


def test_unexpected_worker_error_has_failed_terminal_state(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    future = Future()
    future.set_exception(RuntimeError("Synthetic worker failure"))
    progress = PipelineProgress()
    progress.update(PipelineSnapshot(phase="staging"))
    app.session_state["analysis_job"] = {
        "future": future,
        "cancel": threading.Event(),
        "progress": progress,
        "reported": False,
    }
    app.run()
    assert not app.exception
    assert any("Stage: Failed" in caption.value for caption in app.caption)
    assert any("failed unexpectedly" in error.value for error in app.error)


def test_invalid_upload_is_reported_without_starting_analysis(tmp_path, monkeypatch):
    app = _isolated_app(tmp_path, monkeypatch)
    app.file_uploader[0].upload("bad.mp4", b"not a video").run()
    future = app.session_state["analysis_validation"]["future"]
    try:
        future.result(timeout=20)
    except ValueError:
        pass
    app.run()
    assert not app.exception
    assert app.error
    assert next(button for button in app.button if button.label == "Start analysis").disabled
    assert app.session_state["analysis_job"] is None
    assert not list((tmp_path / "uploads").iterdir())
