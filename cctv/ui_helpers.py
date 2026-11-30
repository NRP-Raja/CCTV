from pathlib import Path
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
        resolved.relative_to(DATA_DIR.resolve())
    except ValueError:
        return None
    return resolved
