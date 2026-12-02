from datetime import datetime
import logging
from pathlib import Path

import streamlit as st

from cctv.ui_helpers import CLIPS_DIR, get_repository, resolve_clip_path, source_clip_ranges


def _local_time(value: str) -> str:
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%d %b %Y, %H:%M")
    except (TypeError, ValueError):
        return value or "Time unavailable"


def _source_name(value: str) -> str:
    return Path(value).name if value else "Unknown source"


def _delete_event(repo, event_id: str) -> None:
    event = next((item for item in repo.list_events() if item["id"] == event_id), None)
    if event is None:
        raise ValueError("Event was not found.")
    if event["status"] == "recording":
        raise ValueError("An event cannot be deleted while it is recording.")
    stored_path = event.get("clip_path")
    clip_path = resolve_clip_path(stored_path)
    if stored_path and clip_path is None:
        raise ValueError("The clip path is outside the clips directory.")
    if clip_path:
        try:
            clip_path.relative_to(CLIPS_DIR.resolve())
        except ValueError as exc:
            raise ValueError("The clip path is outside the clips directory.") from exc
        clip_path.unlink(missing_ok=True)
        clip_path.with_suffix(".json").unlink(missing_ok=True)
    repo.delete_event(event_id)


def _select_timeline_event() -> None:
    points = st.session_state.events_timeline.selection.get("clip", [])
    if not isinstance(points, list) or not points or not isinstance(points[0], dict):
        return
    events = get_repository().list_events()
    current = next(
        (item for item in events if item["id"] == st.session_state.get("selected_event_id")), None
    )
    timeline = source_clip_ranges(events, current) if current else None
    event_id = points[0].get("event")
    if not timeline or event_id not in {item["event"] for item in timeline[1]}:
        return
    event = next(item for item in events if item["id"] == event_id)
    if st.session_state.get("events_category") not in {"All", event["category"].title()}:
        st.session_state.events_category = "All"
    if st.session_state.get("events_status") not in {"All", event["status"].title()}:
        st.session_state.events_status = "All"
    st.session_state.selected_event_id = event["id"]


def _render_timeline(events: list[dict], selected: dict) -> None:
    st.subheader("Source timeline")
    timeline = source_clip_ranges(events, selected)
    if timeline is None:
        st.caption("Source timeline unavailable: the analysis grouping or reliable timing is unknown.")
        return
    duration, ranges = timeline
    if not ranges:
        st.caption("No valid saved clip ranges are available for this source.")
        return
    known_clips = [
        item for item in events
        if item.get("analysis_id") == selected["analysis_id"]
        and item.get("status") in {"saved", "cancelled"}
    ]
    if len(ranges) < len(known_clips):
        st.caption("Some clip ranges have unavailable or inconsistent timing and are omitted.")
    st.caption(
        "Saved clip ranges, including pre-roll and quiet frames. "
        "Select a clip bar or use the event list to open its clip; point events use the list."
    )
    st.vega_lite_chart(
        ranges,
        {
            "layer": [
                {
                    "transform": [{"filter": "datum.end > datum.start"}],
                    "params": [{"name": "clip", "select": {"type": "point", "fields": ["event"]}}],
                    "mark": {"type": "bar", "size": 20},
                    "encoding": {"x2": {"field": "end"}},
                },
                {
                    "transform": [{"filter": "datum.end === datum.start"}],
                    "mark": {"type": "tick", "thickness": 3, "size": 20},
                },
            ],
            "encoding": {
                "x": {
                    "field": "start",
                    "type": "quantitative",
                    "title": "Source time (seconds)",
                    "scale": {"domain": [0, duration]},
                },
                "color": {
                    "field": "selection",
                    "type": "nominal",
                    "title": "Event",
                    "scale": {"domain": ["Selected", "Other"], "range": ["#1f77b4", "#a0a0a0"]},
                },
                "tooltip": [
                    {"field": "event", "type": "nominal", "title": "Event ID"},
                    {"field": "start", "type": "quantitative", "title": "Start (s)"},
                    {"field": "end", "type": "quantitative", "title": "End (s)"},
                ],
            },
        },
        height=85,
        key="events_timeline",
        on_select=_select_timeline_event,
        alt="Saved clip ranges for this source, highlighting the selected event",
    )
    st.caption(f"Source duration: {duration:.1f} seconds from video metadata; timing may vary for variable-frame-rate video.")


repo = get_repository()
st.title("Events")
events = repo.list_events()

if not events:
    st.info("No events yet. Analyse a video and its clips appear here.")
    st.page_link("app_pages/analyse.py", label="Analyse a video", icon=":material/video_file:")
else:
    categories = ["All"] + sorted({item["category"].title() for item in events if item["category"]})
    statuses = ["All"] + sorted({item["status"].title() for item in events if item["status"]})
    selected_category = st.selectbox("Category", categories, key="events_category")
    selected_status = st.selectbox("Status", statuses, key="events_status")
    filtered = [
        item for item in events
        if (selected_category == "All" or item["category"].title() == selected_category)
        and (selected_status == "All" or item["status"].title() == selected_status)
    ]
    selected_id = st.session_state.get("selected_event_id")
    if selected_id not in {item["id"] for item in filtered}:
        selected_id = None
        st.session_state.selected_event_id = None

    if not filtered:
        st.info("No events match these filters.")
    else:
        with st.grid(2, min_column_width=360, gap="medium"):
            with st.container():
                st.subheader(f"{len(filtered)} event(s)")
                for event in filtered:
                    title = f"{event['category'].title()} · {event['zone'] or 'Whole frame'}"
                    meta = (
                        f"{_local_time(event['created_at'])} · {event['duration']:.1f} s · "
                        f"{event['status']} · {_source_name(event['source_label'])} · {event['id'][:8]}"
                    )
                    if st.button(
                        f"{title}\n{meta}",
                        key=f"select_event_{event['id']}",
                        type="primary" if event["id"] == selected_id else "secondary",
                        width="stretch",
                        wrap=True,
                    ):
                        st.session_state.selected_event_id = event["id"]
                        st.rerun()

            with st.container():
                if selected_id is None:
                    st.info("Select an event to review its clip and details.")
                else:
                    selected = next(item for item in filtered if item["id"] == selected_id)
                    st.subheader(f"{selected['category'].title()} · {selected['zone'] or 'Whole frame'}")
                    st.caption("Category is a shape-based estimate, not AI-confirmed identification.")
                    clip_path = resolve_clip_path(selected.get("clip_path"))
                    if selected["status"] in {"saved", "cancelled"} and clip_path and clip_path.is_file():
                        try:
                            clip_data = clip_path.read_bytes()
                            st.video(clip_data, alt="Saved annotated motion event clip")
                            if selected["status"] == "cancelled":
                                st.caption("This is a partial clip from cancelled processing.")
                                if selected.get("error_message"):
                                    st.caption(selected["error_message"])
                            st.download_button(
                                "Download clip",
                                data=clip_data,
                                file_name=clip_path.name,
                                mime="video/mp4",
                                icon=":material/download:",
                            )
                            st.caption("If playback fails in your browser, download the clip or retry.")
                        except OSError:
                            logging.getLogger("cctv.events").exception("Could not read saved clip")
                            st.error("Could not read the saved clip. Check the local log and retry.")
                    elif selected["status"] == "failed":
                        st.error(selected["error_message"] or "The event failed.")
                    elif selected["status"] == "cancelled":
                        st.warning(selected["error_message"] or "The event was cancelled without a playable clip.")
                    elif selected["status"] == "recording":
                        st.info("This event is still being recorded.")
                    else:
                        st.warning("The saved event clip is missing or unavailable.")
                    if selected.get("warning_message"):
                        st.warning(selected["warning_message"])

                    st.caption(f"Event ID: {selected['id']} · Status: {selected['status']}")
                    if clip_path:
                        st.caption(f"Clip: {clip_path.name}")
                    st.caption(
                        f"Source: {_source_name(selected['source_label'])} · "
                        f"{selected['duration']:.1f} seconds · "
                        f"{selected['detection_count']} motion frames"
                    )
                    start, end = selected.get("started_at"), selected.get("ended_at")
                    timing = selected.get("timing_estimated")
                    if start is not None and end is not None and 0 <= start <= end and timing is not None:
                        label = "Source range" if timing == 0 else "Source range (estimated)"
                        st.caption(f"{label}: {start:.1f}–{end:.1f} seconds")
                    else:
                        st.caption("Source range unavailable.")
                    _render_timeline(events, selected)

                    alerts = repo.list_alerts(selected["id"])
                    if alerts:
                        st.markdown("**Alerts and virtual light**")
                        for alert in alerts:
                            st.write(f"{alert['message']} · {_local_time(alert['created_at'])}")

                    confirm_delete = st.checkbox(
                        "Confirm deleting this event and its clip", key=f"confirm_{selected['id']}"
                    )
                    if st.button(
                        "Delete event",
                        icon=":material/delete:",
                        disabled=not confirm_delete or selected["status"] == "recording",
                        key=f"delete_{selected['id']}",
                    ):
                        try:
                            _delete_event(repo, selected["id"])
                            st.session_state.pop("selected_event_id", None)
                            st.rerun()
                        except OSError:
                            logging.getLogger("cctv.events").exception("Could not delete event")
                            st.error("Could not delete the event. Check the local log and retry.")
                        except ValueError as exc:
                            st.error(f"Could not delete the event: {exc}")
