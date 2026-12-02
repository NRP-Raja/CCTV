from concurrent.futures import Future, ThreadPoolExecutor
import logging
from pathlib import Path
import threading
import uuid

import streamlit as st

from cctv.config import DetectionSettings, MotionZone
from cctv.pipeline import PipelineProgress, PipelineResult, PipelineSnapshot, VideoPipeline
from cctv.ui_helpers import CLIPS_DIR, UPLOAD_DIR, get_repository
from cctv.video import MAX_FILE_BYTES, SUPPORTED_SUFFIXES, validate_video


logger = logging.getLogger("cctv.app")


@st.cache_resource
def get_executor() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=2, thread_name_prefix="cctv-analysis")


class UploadCancelled(Exception):
    pass


def _copy_upload(uploaded, cancel_event: threading.Event) -> Path:
    suffix = Path(uploaded.name).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("Unsupported format. Use MP4, AVI, MOV, MKV or WebM.")
    if uploaded.size == 0:
        raise ValueError("The selected file is empty.")
    if uploaded.size > MAX_FILE_BYTES:
        raise ValueError("The selected file exceeds the 2 GB upload limit.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
    copied = False
    try:
        view = uploaded.getbuffer()
        with path.open("xb") as output:
            for offset in range(0, len(view), 1024 * 1024):
                if cancel_event.is_set():
                    raise UploadCancelled()
                output.write(view[offset : offset + 1024 * 1024])
        copied = True
        return path
    finally:
        if not copied:
            path.unlink(missing_ok=True)


def _validate_upload(uploaded, cancel_event: threading.Event):
    path = None
    try:
        path = _copy_upload(uploaded, cancel_event)
        if cancel_event.is_set():
            raise UploadCancelled()
        return validate_video(path)
    finally:
        if path:
            path.unlink(missing_ok=True)


def _run_analysis(uploaded, settings, away_mode, cancel_event, progress, repo):
    path = None
    try:
        progress.update(PipelineSnapshot(phase="staging"))
        path = _copy_upload(uploaded, cancel_event)
        if cancel_event.is_set():
            raise UploadCancelled()
        return VideoPipeline(CLIPS_DIR, repo).process(
            path,
            settings,
            cancel_check=cancel_event.is_set,
            progress=progress,
            away_mode=away_mode,
            source_label=Path(uploaded.name).name,
        )
    except UploadCancelled:
        progress.update(PipelineSnapshot(phase="cancelled"))
        return PipelineResult("cancelled", [], [], 0, 0)
    finally:
        if path:
            path.unlink(missing_ok=True)


def _source_changed():
    st.session_state.source_changed = True


def _clear_source():
    st.session_state.analysis_upload = None
    st.session_state.analysis_validation = None
    st.session_state.analysis_job = None
    st.session_state.analysis_result = None
    st.session_state.source_changed = False
    st.session_state.uploader_generation += 1


def _time_label(seconds: float) -> str:
    minutes, remainder = divmod(int(seconds), 60)
    return f"{minutes:02d}:{remainder:02d}"


def _render_timeline(result: PipelineResult, info):
    duration = (
        info.frame_count / info.fps
        if info.frame_count > 0 and info.fps > 0 and not info.fps_estimated
        else 0
    )
    ranges = [
        {"start": event.started_at, "end": event.ended_at, "event": index}
        for index, event in enumerate(result.events, 1)
        if event.status in {"saved", "cancelled"}
        and 0 <= event.started_at <= event.ended_at <= duration
    ]
    if not duration:
        st.caption("Source duration is unavailable; the event timeline cannot be displayed.")
    elif ranges:
        st.caption("Saved clip ranges in source time (including pre-roll and quiet frames)")
        st.vega_lite_chart(
            ranges,
            {
                "mark": {"type": "bar", "size": 20},
                "encoding": {
                    "x": {
                        "field": "start",
                        "type": "quantitative",
                        "title": "Source time (seconds)",
                        "scale": {"domain": [0, duration]},
                    },
                    "x2": {"field": "end"},
                    "tooltip": [
                        {"field": "event", "type": "ordinal", "title": "Event"},
                        {"field": "start", "type": "quantitative", "title": "Start (s)"},
                        {"field": "end", "type": "quantitative", "title": "End (s)"},
                    ],
                },
            },
            height=75,
            alt="Saved event clip ranges along the source video",
        )
        st.caption(f"00:00 to {_time_label(duration)} (duration from video metadata)")
    elif result.events:
        st.caption("Event ranges are unavailable or outside the reported source duration.")


def _monitor_running() -> bool:
    validation = st.session_state.get("analysis_validation")
    job = st.session_state.get("analysis_job")
    return bool((validation and not validation["reported"]) or (job and not job["reported"]))


@st.fragment(run_every="500ms" if _monitor_running() else None)
def _render_job_monitor():
    validation = st.session_state.analysis_validation
    job = st.session_state.analysis_job
    if validation and not validation["reported"]:
        future: Future = validation["future"]
        if not future.done():
            st.info("Validating source. Please wait.")
            if st.button("Cancel validation", key="cancel_validation"):
                validation["cancel"].set()
                st.warning("Stopping validation and cleaning up the staged file.")
        else:
            try:
                validation["info"] = future.result()
            except UploadCancelled:
                validation["error"] = "Validation cancelled. Reset or select a video to try again."
            except ValueError as exc:
                validation["error"] = str(exc)
            except OSError:
                logger.exception("Could not stage or validate the upload")
                validation["error"] = "Could not read the upload. Check disk space and try again."
            except Exception:
                logger.exception("Unexpected error while validating the upload")
                validation["error"] = "Validation failed unexpectedly. See the local log for details."
            validation["reported"] = True
            st.rerun()
        return

    if not job:
        if validation and validation["info"]:
            st.caption("Video validated. Choose settings and start analysis.")
        else:
            st.caption("Select a video to validate it before starting analysis.")
        return

    future = job["future"]
    snapshot = job["progress"].snapshot()
    st.session_state.virtual_light_on = snapshot.light_on
    phases = {
        "idle": "Preparing analysis",
        "staging": "Preparing source",
        "analysing": "Analysing frames",
        "recording": "Analysing frames and recording an event",
        "saving": "Saving event clip",
        "finalising": "Finalising output and checking the clip",
        "completed": "Complete",
        "cancelled": "Cancelled",
        "failed": "Failed",
    }
    phase = phases.get(snapshot.phase, snapshot.phase)
    if future.done() and job["reported"] and st.session_state.analysis_result:
        phase = phases.get(
            st.session_state.analysis_result.status, st.session_state.analysis_result.status
        )
    if not future.done() and snapshot.phase in {"completed", "cancelled", "failed"}:
        phase = "Cleaning up the staged source"
    if not future.done() and job["cancel"].is_set():
        phase = f"Stopping safely: {phase}"
    st.caption(f"Stage: {phase}")
    total = snapshot.total_frames
    if snapshot.phase in {"analysing", "recording"} and total > 0 and snapshot.processed < total:
        st.progress(
            min(99, int(snapshot.processed * 100 / total)),
            text="Frame progress (video metadata estimate)",
        )
    if snapshot.processed or total:
        total_label = str(total) if total > 0 else "unknown"
        elapsed = snapshot.elapsed_seconds
        rate = f" · {snapshot.processed / elapsed:.1f} processing fps" if elapsed > 0 else ""
        st.caption(
            f"Frame {snapshot.processed} of {total_label} · "
            f"Source {_time_label(snapshot.source_seconds)} · "
            f"Elapsed {_time_label(elapsed)} · {snapshot.event_count} event(s){rate}"
        )
    if snapshot.frame is not None:
        st.image(snapshot.frame, channels="BGR", alt="Last processed frame with zone overlays", width="stretch")
    if not future.done():
        if st.button("Cancel", key="cancel_analysis", icon=":material/stop:", disabled=job["cancel"].is_set()):
            job["cancel"].set()
            st.rerun(scope="fragment")
        return
    if not job["reported"]:
        try:
            st.session_state.analysis_result = future.result()
        except Exception:
            logger.exception("Analysis worker failed unexpectedly")
            st.session_state.analysis_result = PipelineResult(
                "failed", [], [], snapshot.processed, 0,
                "Analysis failed unexpectedly. See the local log for details.",
            )
        job["reported"] = True
        st.rerun()

    result = st.session_state.analysis_result
    if result:
        if result.status == "failed":
            st.error(result.error or "Analysis failed. Reset and try again.")
        elif result.status == "cancelled":
            st.warning(f"Analysis cancelled. {len(result.clip_paths)} event clip(s) saved.")
        elif any(event.status == "failed" for event in result.events):
            st.warning("Analysis finished, but at least one event clip could not be saved. Check Events and the local log.")
        elif result.clip_paths:
            st.success(f"{len(result.clip_paths)} event clip(s) · {result.frames_processed} frames analysed.")
        elif result.detections:
            st.info("Motion was detected, but no event met the recording criteria.")
        else:
            st.info("No motion found. Try higher sensitivity or a smaller minimum size.")
        if result.clip_paths:
            for warning in {event.warning for event in result.events if event.warning}:
                st.warning(warning)
            clip = result.clip_paths[-1]
            if clip.is_file():
                st.video(str(clip), alt="Most recent saved annotated event clip")
            else:
                st.warning("The most recent clip is no longer available.")
            _render_timeline(result, job["video_info"])
            st.page_link("app_pages/events.py", label="Review saved events", icon=":material/list_alt:")


repo = get_repository()
st.title("Analyse")
st.caption("Scan local footage for movement and save annotated event clips.")
st.session_state.setdefault("analysis_upload", None)
st.session_state.setdefault("analysis_validation", None)
st.session_state.setdefault("analysis_job", None)
st.session_state.setdefault("analysis_result", None)
st.session_state.setdefault("source_changed", False)
st.session_state.setdefault("uploader_generation", 0)

validation = st.session_state.analysis_validation
job = st.session_state.analysis_job
busy = bool(
    (validation and not validation["future"].done())
    or (job and not job["future"].done())
)
uploaded = None
if st.session_state.analysis_upload is None:
    uploaded = st.file_uploader(
        "Video",
        type=["mp4", "avi", "mov", "mkv", "webm"],
        accept_multiple_files=False,
        help="Select one MP4, AVI, MOV, MKV or WebM video, up to 2 GB.",
        key=f"analysis_upload_widget_{st.session_state.uploader_generation}",
        on_change=_source_changed,
        disabled=busy,
    )

if st.session_state.source_changed:
    st.session_state.source_changed = False
    st.session_state.analysis_upload = uploaded
    st.session_state.analysis_job = None
    st.session_state.analysis_result = None
    st.session_state.analysis_validation = None
    if uploaded:
        cancel_event = threading.Event()
        st.session_state.analysis_validation = {
            "future": get_executor().submit(_validate_upload, uploaded, cancel_event),
            "cancel": cancel_event,
            "reported": False,
            "info": None,
            "error": None,
        }
        st.rerun()

validation = st.session_state.analysis_validation
job = st.session_state.analysis_job
selected_upload = st.session_state.analysis_upload
busy = bool(
    (validation and not validation["future"].done())
    or (job and not job["future"].done())
)
if selected_upload:
    st.caption(f"Selected: {Path(selected_upload.name).name} · {selected_upload.size / (1024 * 1024):.2f} MiB")
    if validation and validation["reported"]:
        if validation["error"]:
            st.error(validation["error"])
        elif validation["info"]:
            info = validation["info"]
            duration = (
                _time_label(info.frame_count / info.fps)
                if info.frame_count > 0 and not info.fps_estimated else "unknown"
            )
            fps = f"{info.fps:g} fps" if not info.fps_estimated else "FPS unavailable (25 fps timing fallback)"
            st.caption(
                f"Valid video · {info.width} × {info.height} · {fps} · "
                f"Duration {duration} (from metadata)"
            )

if selected_upload:
    if st.button("Choose another video / reset", disabled=busy, icon=":material/restart_alt:"):
        _clear_source()
        st.rerun()

saved_settings = repo.get_setting("detection_settings", {})
sensitivity_labels = {"Low": 2, "Medium": 5, "High": 8}
selected_sensitivity = next(
    (label for label, value in sensitivity_labels.items() if value == saved_settings.get("sensitivity", 5)),
    "Medium",
)

with st.grid(2, min_column_width=360, gap="medium"):
    with st.container():
        st.subheader("Preview")
        with st.container(border=True):
            _render_job_monitor()

    with st.container():
        st.subheader("Detection")
        with st.container(border=True):
            sensitivity_label = st.segmented_control(
                "Sensitivity", ["Low", "Medium", "High"], default=selected_sensitivity,
                key="sensitivity_label", persist_state="session",
            )
            min_area_pct = st.slider(
                "Minimum size (% of frame)", 0.01, 10.0,
                float(saved_settings.get("min_area_pct", 0.4)), 0.01,
                key="analysis_min_area", persist_state="session",
            )
            pre_roll = st.slider(
                "Pre-roll (seconds)", 0.0, 5.0, float(saved_settings.get("pre_roll_seconds", 2.0)), 0.5,
                key="analysis_pre_roll", persist_state="session",
            )
            quiet_seconds = st.slider(
                "Quiet period (seconds)", 0.5, 10.0, float(saved_settings.get("quiet_seconds", 1.5)), 0.5,
                key="analysis_quiet_seconds", persist_state="session",
            )
            with st.expander("More settings"):
                persistence = st.slider(
                    "Confirmation frames", 1, 15, int(saved_settings.get("persistence_frames", 3)),
                    key="analysis_persistence", persist_state="session",
                )
                blur_size = st.slider(
                    "Blur size (pixels)", 1, 41, int(saved_settings.get("blur_size", 21)), 2,
                    key="analysis_blur", persist_state="session",
                )

            zone_payload = repo.get_setting("motion_zones", [])
            zones = tuple(MotionZone(**item) for item in zone_payload)
            away_mode = bool(repo.get_setting("away_mode", False))
            st.caption(f"{len(zones)} motion zone(s) configured. Away mode is {'on' if away_mode else 'off'}.")

            ready = bool(
                selected_upload and validation and validation["reported"]
                and validation["info"] and not validation["error"]
            )
            if st.button(
                "Start analysis", type="primary", icon=":material/play_arrow:",
                disabled=not ready or busy or bool(job and not job["reported"]),
            ):
                try:
                    settings = DetectionSettings(
                        sensitivity=sensitivity_labels[sensitivity_label or "Medium"],
                        min_area_pct=min_area_pct,
                        persistence_frames=persistence,
                        quiet_seconds=quiet_seconds,
                        pre_roll_seconds=pre_roll,
                        blur_size=blur_size,
                        zones=zones,
                    )
                    repo.set_setting("detection_settings", settings.to_dict())
                    cancel_event = threading.Event()
                    progress = PipelineProgress()
                    future = get_executor().submit(
                        _run_analysis, selected_upload, settings, away_mode, cancel_event, progress, repo
                    )
                    st.session_state.analysis_job = {
                        "future": future,
                        "cancel": cancel_event,
                        "progress": progress,
                        "video_info": validation["info"],
                        "reported": False,
                    }
                    st.session_state.analysis_result = None
                    st.rerun()
                except (ValueError, OSError, RuntimeError) as exc:
                    logger.exception("Could not start analysis")
                    st.error(f"Could not start analysis: {exc}")
