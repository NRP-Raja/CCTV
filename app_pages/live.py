from concurrent.futures import Future, ThreadPoolExecutor
import logging
import threading
import time

import streamlit as st

from cctv.config import DetectionSettings
from cctv.pipeline import PipelineProgress, PipelineResult, PipelineSnapshot, VideoPipeline
from cctv.storage import EventRepository
from cctv.ui_helpers import CLIPS_DIR, get_repository
from cctv.video import CameraFrameSource


logger = logging.getLogger("cctv.live")


@st.cache_resource
def _get_executor() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=2, thread_name_prefix="cctv-live")


def _settings_from_repository(repo: EventRepository) -> DetectionSettings:
    settings = dict(repo.get_setting("detection_settings", {}) or {})
    settings["zones"] = repo.get_setting("motion_zones", []) or []
    return DetectionSettings.from_dict(settings)


def _watch_session(
    cancel: threading.Event,
    heartbeat: list[float],
    finished: threading.Event,
) -> None:
    while not finished.wait(1.0):
        if time.monotonic() - heartbeat[0] > 5.0:
            logger.warning("Stopping camera because its Streamlit session stopped updating.")
            cancel.set()
            return


def _run_monitor(
    device_index: int,
    settings: DetectionSettings,
    away_mode: bool,
    cancel: threading.Event,
    progress: PipelineProgress,
    heartbeat: list[float],
    repo: EventRepository,
) -> PipelineResult:
    progress.update(PipelineSnapshot(phase="starting"))
    watchdog_finished = threading.Event()
    watchdog = threading.Thread(
        target=_watch_session,
        args=(cancel, heartbeat, watchdog_finished),
        name="cctv-live-session-watchdog",
        daemon=True,
    )
    watchdog.start()
    source = None
    try:
        if cancel.is_set():
            return PipelineResult("cancelled", [], [], 0, 0)
        source = CameraFrameSource(device_index)
        if cancel.is_set():
            return PipelineResult("cancelled", [], [], 0, 0)
        progress.update(PipelineSnapshot(phase="live"))
        return VideoPipeline(CLIPS_DIR, repo).process(
            source,
            settings,
            cancel_check=cancel.is_set,
            progress=progress,
            away_mode=away_mode,
            source_label=f"Camera {device_index}",
        )
    except ValueError as exc:
        logger.warning("Could not start camera %s: %s", device_index, exc)
        return PipelineResult("failed", [], [], 0, 0, str(exc))
    except Exception:
        logger.exception("Live camera monitoring failed unexpectedly")
        return PipelineResult(
            "failed", [], [], 0, 0,
            "Camera monitoring failed unexpectedly. See the local log for details.",
        )
    finally:
        watchdog_finished.set()
        watchdog.join(timeout=1.5)
        if source is not None:
            source.close()


def _monitor_is_running() -> bool:
    job = st.session_state.get("live_monitor_job")
    return bool(job and not job["future"].done())


def _render_recent_alerts(repo: EventRepository) -> None:
    st.subheader("Latest alerts")
    alerts = repo.list_alerts()[:5]
    if not alerts:
        st.caption("No alerts have been recorded yet.")
        return
    for alert in alerts:
        st.caption(
            f"{alert['created_at']} · {alert['alert_type']} · "
            f"{alert['message']} · {alert['status']}"
        )


@st.fragment(run_every="500ms" if _monitor_is_running() else None)
def _render_monitor(repo: EventRepository) -> None:
    job = st.session_state.get("live_monitor_job")
    if not job:
        st.info("Camera is idle. It opens only after you select an index and start monitoring.")
        _render_recent_alerts(repo)
        return

    job["heartbeat"][0] = time.monotonic()
    future: Future = job["future"]
    if future.done() and not job["reported"]:
        try:
            job["result"] = future.result()
        except Exception:
            logger.exception("Live camera worker failed unexpectedly")
            job["result"] = PipelineResult(
                "failed", [], [], 0, 0,
                "Camera monitoring failed unexpectedly. See the local log for details.",
            )
        job["reported"] = True
        st.rerun()

    progress: PipelineProgress = job["progress"]
    snapshot = progress.snapshot()
    if not future.done():
        if job["cancel"].is_set():
            st.warning("Stopping safely. Any active event clip will be finalised.")
        elif snapshot.phase == "starting":
            st.badge("Starting camera", icon=":material/videocam:", color="orange")
        else:
            st.badge("Camera on", icon=":material/videocam:", color="orange")

        phase = {
            "starting": "Opening camera",
            "live": "Monitoring for movement",
            "analysing": "Monitoring for movement",
            "recording": "Recording an event",
            "saving": "Saving the event clip",
            "finalising": "Finalising the event clip",
        }.get(snapshot.phase, snapshot.phase)
        st.caption(f"Stage: {phase}")
        elapsed = snapshot.elapsed_seconds
        processing_fps = snapshot.processed / elapsed if elapsed > 0 else 0.0
        event_count = snapshot.event_count + (snapshot.phase == "recording")
        with st.grid(4, min_column_width=150, gap="small"):
            st.metric("Processing fps", f"{processing_fps:.1f}")
            st.metric("Frames dropped", snapshot.dropped_frames)
            st.metric("Events", event_count)
            st.metric("Elapsed", f"{elapsed:.0f} s")
        st.caption(
            "Dropped frames counts frames replaced in the app's one-frame queue; "
            "it cannot detect frames lost inside the camera driver."
        )
        if snapshot.frame is not None:
            st.image(
                snapshot.frame,
                channels="BGR",
                alt="Current local camera frame with motion-zone overlays",
                width="stretch",
            )
        if st.button(
            "Stop monitoring",
            key="stop_live_monitor",
            icon=":material/stop:",
            type="primary",
        ):
            job["cancel"].set()
            st.rerun()
    elif job["reported"]:
        result: PipelineResult = job["result"]
        if result.status == "failed":
            st.error(result.error or "Camera monitoring failed.")
            if result.clip_paths:
                st.warning(f"{len(result.clip_paths)} partial event clip(s) were saved.")
        elif result.status == "cancelled":
            st.info(f"Monitoring stopped. {len(result.clip_paths)} event clip(s) saved.")
        else:
            st.success(f"Monitoring finished. {len(result.clip_paths)} event clip(s) saved.")
        st.page_link("app_pages/events.py", label="Review saved events", icon=":material/list_alt:")

    _render_recent_alerts(repo)


repo = get_repository()
st.title("Live monitor")
st.caption(
    "Monitor a camera attached to this computer. The camera is opened only after "
    "you press Start monitoring; this page does not upload camera footage."
)
st.info(
    "Camera frames are held in memory, not saved as a continuous stream. Detected "
    "event clips, event metadata and the app's local event log are stored locally. "
    "This is not browser-camera access."
)
st.session_state.setdefault("live_monitor_job", None)
job = st.session_state.live_monitor_job
active = bool(job and not job["future"].done())

device_index = st.number_input(
    "OpenCV camera index",
    min_value=0,
    max_value=10,
    value=0,
    step=1,
    disabled=active,
    help="Usually 0 for the default camera. Choosing an index does not open or probe the device.",
)

if st.button(
    "Start monitoring",
    key="start_live_monitor",
    type="primary",
    icon=":material/videocam:",
    disabled=active,
):
    try:
        settings = _settings_from_repository(repo)
        cancel = threading.Event()
        progress = PipelineProgress()
        heartbeat = [time.monotonic()]
        future = _get_executor().submit(
            _run_monitor,
            int(device_index),
            settings,
            bool(repo.get_setting("away_mode", False)),
            cancel,
            progress,
            heartbeat,
            repo,
        )
        st.session_state.live_monitor_job = {
            "future": future,
            "cancel": cancel,
            "progress": progress,
            "heartbeat": heartbeat,
            "reported": False,
            "result": None,
        }
        st.rerun()
    except (ValueError, OSError, RuntimeError) as exc:
        logger.exception("Could not start local camera monitoring")
        st.error(f"Could not start camera monitoring: {exc}")

_render_monitor(repo)
