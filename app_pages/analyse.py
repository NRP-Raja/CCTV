from concurrent.futures import Future, ThreadPoolExecutor
import hashlib
import logging
from pathlib import Path
import threading

import streamlit as st

from cctv.config import DetectionSettings, MotionZone
from cctv.pipeline import PipelineProgress, VideoPipeline
from cctv.ui_helpers import CLIPS_DIR, DATA_DIR, UPLOAD_DIR, get_repository
from cctv.video import validate_video


@st.cache_resource
def get_executor() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=2, thread_name_prefix="cctv-analysis")


def _copy_upload(uploaded) -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    original_name = Path(uploaded.name).name
    suffix = Path(original_name).suffix.lower()
    if suffix not in {".mp4", ".avi", ".mov", ".mkv", ".webm"}:
        raise ValueError("Unsupported format. Use MP4, AVI, MOV, MKV or WebM.")
    view = uploaded.getbuffer()
    hasher = hashlib.sha256()
    temporary = UPLOAD_DIR / f"{threading.get_ident()}-upload{suffix}"
    try:
        with temporary.open("wb") as output:
            for offset in range(0, len(view), 1024 * 1024):
                chunk = view[offset : offset + 1024 * 1024]
                hasher.update(chunk)
                output.write(chunk)
        path = UPLOAD_DIR / f"{hasher.hexdigest()[:12]}-{original_name}"
        temporary.replace(path)
        return path
    except OSError:
        temporary.unlink(missing_ok=True)
        raise


def _run_analysis(path, settings, away_mode, cancel_event, progress, repo):
    try:
        return VideoPipeline(CLIPS_DIR, repo).process(
            path,
            settings,
            cancel_check=cancel_event.is_set,
            progress=progress,
            away_mode=away_mode,
        )
    finally:
        path.unlink(missing_ok=True)


@st.fragment(run_every="300ms")
def _render_job_monitor():
    job = st.session_state.get("analysis_job")
    if not job:
        return
    future: Future = job["future"]
    snapshot = job["progress"].snapshot()
    st.session_state.virtual_light_on = snapshot.light_on
    total = snapshot.total_frames
    percent = min(1.0, snapshot.processed / total) if total > 0 else 0.0
    st.progress(percent, text=f"Frame {snapshot.processed} of {total or 'unknown'}")
    if snapshot.frame is not None:
        st.image(snapshot.frame, channels="BGR", alt="Current annotated video frame", width="stretch")
    st.caption(f"Status: {snapshot.phase}. Virtual light: {'on' if snapshot.light_on else 'off'}.")
    if not future.done() and st.button(
        "Cancel", key="cancel_analysis", icon=":material/stop:"
    ):
        job["cancel"].set()
        st.warning("Stopping after the current frame.")
    if future.done():
        if not job["reported"]:
            result = future.result()
            st.session_state["analysis_result"] = result
            job["reported"] = True
            st.rerun()
        return


repo = get_repository()
st.title("Analyse")
st.caption("Scan local footage for movement and save annotated event clips.")
st.session_state.setdefault("analysis_job", None)
st.session_state.setdefault("analysis_result", None)

uploaded = st.file_uploader(
    "Video",
    type=["mp4", "avi", "mov", "mkv", "webm"],
    help="MP4, AVI, MOV, MKV or WebM, up to 2 GB.",
    disabled=(
        st.session_state.analysis_job is not None
        and not st.session_state.analysis_job["future"].done()
    ),
)

saved_settings = repo.get_setting("detection_settings", {})
saved_sensitivity = saved_settings.get("sensitivity", 5)
sensitivity_labels = {"Low": 2, "Medium": 5, "High": 8}
selected_sensitivity = next(
    (label for label, value in sensitivity_labels.items() if value == saved_sensitivity),
    "Medium",
)

left, right = st.columns([8, 4], gap="medium")
with left:
    st.subheader("Preview")
    preview_slot = st.container(border=True)
    if st.session_state.analysis_job:
        with preview_slot:
            _render_job_monitor()
            if (
                st.session_state.analysis_job["future"].done()
                and st.session_state.analysis_result
            ):
                result = st.session_state.analysis_result
                if result.clip_paths:
                    st.video(
                        str(result.clip_paths[-1]),
                        alt="Most recent annotated motion event",
                    )
                else:
                    st.info("No motion found. Try higher sensitivity or a smaller minimum size.")
    elif st.session_state.analysis_result:
        result = st.session_state.analysis_result
        if result.clip_paths:
            with preview_slot:
                st.video(
                    str(result.clip_paths[-1]),
                    alt="Most recent annotated motion event",
                )
        else:
            with preview_slot:
                st.info("No motion found. Try higher sensitivity or a smaller minimum size.")
    else:
        with preview_slot:
            st.caption("Choose a video to see its preview and motion events.")

with right:
    st.subheader("Detection")
    with st.container(border=True):
        sensitivity_label = st.segmented_control(
            "Sensitivity",
            ["Low", "Medium", "High"],
            default=selected_sensitivity,
            key="sensitivity_label",
        )
        min_area_pct = st.slider(
            "Minimum size (% of frame)",
            0.01,
            10.0,
            float(saved_settings.get("min_area_pct", 0.4)),
            0.01,
        )
        pre_roll = st.slider(
            "Pre-roll (seconds)", 0.0, 5.0, float(saved_settings.get("pre_roll_seconds", 2.0)), 0.5
        )
        quiet_seconds = st.slider(
            "Quiet period (seconds)",
            0.5,
            10.0,
            float(saved_settings.get("quiet_seconds", 1.5)),
            0.5,
        )
        with st.expander("More settings"):
            persistence = st.slider(
                "Confirmation frames",
                1,
                15,
                int(saved_settings.get("persistence_frames", 3)),
            )
            blur_size = st.slider(
                "Blur size (pixels)", 1, 41, int(saved_settings.get("blur_size", 21)), 2
            )

        zone_payload = repo.get_setting("motion_zones", [])
        zones = tuple(MotionZone(**item) for item in zone_payload)
        away_mode = bool(repo.get_setting("away_mode", False))
        st.caption(
            f"{len(zones)} motion zone(s) configured. Away mode is {'on' if away_mode else 'off'}."
        )

        if st.button(
            "Start analysis",
            type="primary",
            icon=":material/play_arrow:",
            disabled=(
                uploaded is None
                or (
                    st.session_state.analysis_job is not None
                    and not st.session_state.analysis_job["future"].done()
                )
            ),
        ):
            source_path = None
            try:
                source_path = _copy_upload(uploaded)
                info = validate_video(source_path)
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
                    _run_analysis,
                    source_path,
                    settings,
                    away_mode,
                    cancel_event,
                    progress,
                    repo,
                )
                st.session_state.analysis_job = {
                    "future": future,
                    "cancel": cancel_event,
                    "progress": progress,
                    "video_info": info,
                    "reported": False,
                }
                st.session_state.analysis_result = None
                st.rerun()
            except ValueError as exc:
                if source_path:
                    source_path.unlink(missing_ok=True)
                st.error(str(exc), icon=":material/error:")
            except OSError:
                if source_path:
                    source_path.unlink(missing_ok=True)
                logging.getLogger("cctv.app").exception("Unable to stage uploaded video")
                st.error("Could not save this upload. Check available disk space and try again.")

if st.session_state.analysis_result and (
    st.session_state.analysis_job is None
    or st.session_state.analysis_job["future"].done()
):
    result = st.session_state.analysis_result
    if result.status == "failed":
        st.error(result.error or "Analysis failed.", icon=":material/error:")
    elif result.status == "cancelled":
        st.warning(f"Analysis cancelled. {len(result.clip_paths)} event clip(s) saved.")
    elif result.clip_paths:
        st.success(
            f"{len(result.clip_paths)} event clip(s) in "
            f"{result.frames_processed} frames. {result.detections} motion frames."
        )
