from concurrent.futures import Future
from pathlib import Path

from streamlit.testing.v1 import AppTest

from cctv.pipeline import PipelineProgress


def test_streamlit_pages_load_without_exceptions(tmp_path, monkeypatch):
    project_dir = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("CCTV_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(str(project_dir / "app.py"), default_timeout=20).run()
    assert not app.exception

    for page in (
        "app_pages/events.py",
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
