from pathlib import Path
import math
import os

import streamlit as st

from cctv.storage import EventRepository


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("CCTV_DATA_DIR", BASE_DIR / "data")).resolve()
UPLOAD_DIR = DATA_DIR / "uploads"
CLIPS_DIR = DATA_DIR / "clips"
DB_PATH = DATA_DIR / "cctv.sqlite3"


@st.cache_resource
def get_repository() -> EventRepository:
    return EventRepository(DB_PATH)


def resolve_clip_path(stored_path: str | None) -> Path | None:
    if not stored_path:
        return None
    candidate = Path(stored_path)
    if not candidate.is_absolute():
        candidate = DATA_DIR / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(CLIPS_DIR.resolve())
    except ValueError:
        return None
    return resolved


def source_clip_ranges(events: list[dict], selected: dict) -> tuple[float, list[dict]] | None:
    analysis_id = selected.get("analysis_id")
    duration = selected.get("source_duration")
    if (
        not analysis_id
        or selected.get("timing_estimated") != 0
        or not isinstance(duration, (int, float))
        or not math.isfinite(duration)
        or duration <= 0
    ):
        return None
    ranges = []
    for event in events:
        if (
            event.get("analysis_id") != analysis_id
            or event.get("timing_estimated") != 0
            or event.get("source_duration") != duration
            or event.get("status") not in {"saved", "cancelled"}
        ):
            continue
        start, end = event.get("started_at"), event.get("ended_at")
        if (
            isinstance(start, (int, float))
            and isinstance(end, (int, float))
            and math.isfinite(start)
            and math.isfinite(end)
            and 0 <= start <= end <= duration
        ):
            ranges.append({
                "start": start,
                "end": end,
                "event": event["id"],
                "selection": "Selected" if event["id"] == selected["id"] else "Other",
            })
    return duration, ranges
