import logging

import streamlit as st

from cctv.ui_helpers import DATA_DIR, get_repository


DATA_DIR.mkdir(parents=True, exist_ok=True)
logger = logging.getLogger("cctv")
logger.setLevel(logging.INFO)
if not any(
    getattr(handler, "baseFilename", None) == str((DATA_DIR / "cctv.log").resolve())
    for handler in logger.handlers
):
    file_handler = logging.FileHandler(DATA_DIR / "cctv.log", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logger.addHandler(file_handler)

st.set_page_config(page_title="CCTV Motion Monitor", layout="wide")
st.session_state.setdefault("selected_event_id", None)
st.session_state.setdefault("virtual_light_on", False)
repo = get_repository()
if "away_mode_widget" not in st.session_state:
    st.session_state.away_mode_widget = bool(repo.get_setting("away_mode", False))

page = st.navigation(
    [
        st.Page(
            "app_pages/analyse.py",
            title="Analyse",
            icon=":material/video_file:",
            help="Analyse a local video, adjust motion settings, and review the latest annotated clip.",
        ),
        st.Page(
            "app_pages/events.py",
            title="Events",
            icon=":material/list_alt:",
            help="Filter saved events, inspect clips and metadata, and delete an event when no longer needed.",
        ),
        st.Page(
            "app_pages/zones.py",
            title="Zones and alerts",
            icon=":material/crop_free:",
            help="Set included or excluded motion zones and arm simulated alerts and light rules.",
        ),
        st.Page(
            "app_pages/help.py",
            title="Help and privacy",
            icon=":material/privacy_tip:",
            help="Learn how local footage is stored and understand detection limits and supported formats.",
        ),
    ],
    position="sidebar",
)
with st.sidebar:
    st.header("CCTV Motion Monitor")
    analysis_job = st.session_state.get("analysis_job")
    is_processing = analysis_job is not None and not analysis_job["future"].done()
    activity = "Analysing" if is_processing else "Idle"
    st.badge(
        activity,
        icon=":material/sensors:",
        color="orange" if activity == "Analysing" else "gray",
    )
    st.caption(
        f"Away mode {'on' if st.session_state.get('away_mode_widget', False) else 'off'}"
    )
page.run()
