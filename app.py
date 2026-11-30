from pathlib import Path
import hashlib
import shutil

import streamlit as st

from cctv.config import DetectionSettings
from cctv.pipeline import VideoPipeline
from cctv.storage import EventRepository
from cctv.video import validate_video


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
CLIPS_DIR = DATA_DIR / "clips"
DB_PATH = DATA_DIR / "cctv.sqlite3"

st.set_page_config(page_title="CCTV Motion Monitor", layout="wide")
st.title("CCTV Smart Home Security Monitor")

repo = EventRepository(DB_PATH)

st.sidebar.header("Navigation")
page = st.sidebar.radio("Page", ["Analyse", "Events", "Privacy & Help"])

if page == "Analyse":
    st.subheader("Analyse local footage")
    uploaded = st.file_uploader(
        "Choose a video",
        type=["mp4", "avi", "mov", "mkv", "webm"],
    )

    col1, col2 = st.columns(2)
    with col1:
        sensitivity = st.slider("Sensitivity", 10, 50, 24)
        min_area = st.slider("Minimum motion area (pixels)", 100, 10000, 1200, 100)
    with col2:
        persistence = st.slider("Confirmation frames", 1, 15, 3)
        quiet_seconds = st.slider("Quiet period (seconds)", 0.5, 10.0, 1.5, 0.5)

    if st.button("Start analysis", type="primary", disabled=uploaded is None):
        try:
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256(uploaded.getvalue()).hexdigest()[:12]
            source_path = UPLOAD_DIR / f"{digest}-{uploaded.name}"
            source_path.write_bytes(uploaded.getvalue())
            info = validate_video(source_path)
            settings = DetectionSettings(
                sensitivity=sensitivity,
                min_area=min_area,
                persistence_frames=persistence,
                quiet_seconds=quiet_seconds,
            )

            progress = st.progress(0, text="Validating and processing video")
            preview = st.empty()

            def update_preview(frame, processed, source_seconds):
                progress.progress(
                    min(0.99, processed / max(info.frame_count, processed)),
                    text=f"Processing frame {processed} ({source_seconds}s)",
                )
                preview.image(frame, channels="BGR", use_container_width=True)

            pipeline = VideoPipeline(CLIPS_DIR, repo, update_preview)
            result = pipeline.process(source_path, settings)
            progress.progress(1.0, text="Processing complete")

            if result.status == "failed":
                st.error(result.error or "Processing failed.")
            elif result.status == "cancelled":
                st.warning("Processing was cancelled.")
            else:
                if result.clip_paths:
                    st.success(
                        f"Completed: {result.frames_processed} frames, "
                        f"{len(result.clip_paths)} event clip(s), {result.detections} detections."
                    )
                else:
                    st.info("Completed with no confirmed motion events.")
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Unexpected processing error: {exc}")

elif page == "Events":
    st.subheader("Recorded motion events")
    events = repo.list_events()
    if not events:
        st.info("No events recorded yet.")
    else:
        for event in events:
            with st.expander(
                f"{event['created_at']} - {event['status']} - {event['source_label']}"
            ):
                st.write(f"Duration: {event['duration']:.2f} seconds")
                st.write(f"Detections: {event['detection_count']}")
                clip_path = Path(event["clip_path"]) if event["clip_path"] else None
                if event["status"] == "saved" and clip_path and clip_path.is_file():
                    st.video(str(clip_path))
                elif event["status"] == "failed":
                    st.error(event["error_message"] or "The event failed.")
                elif event["status"] == "cancelled":
                    st.warning(event["error_message"] or "The event was cancelled.")

else:
    st.subheader("Privacy & Help")
    st.markdown(
        """
        - Processing is local: uploaded files and metadata remain on this computer.
        - Generated clips and the SQLite database are ignored by Git.
        - Use synthetic, licensed or consented footage only.
        - Motion detection does not identify people or prove intrusion.
        - Supported formats: MP4, AVI, MOV, MKV and WebM.
        - Run with: `python -m streamlit run app.py`
        """
    )
