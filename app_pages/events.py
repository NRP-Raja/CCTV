from datetime import datetime

import streamlit as st

from cctv.ui_helpers import get_repository, resolve_clip_path


def _local_time(value: str) -> str:
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%d %b, %H:%M")
    except (TypeError, ValueError):
        return value or "Time unavailable"


def _delete_event(repo, event_id: str) -> None:
    events = repo.list_events()
    event = next((item for item in events if item["id"] == event_id), None)
    if event is None:
        raise ValueError("Event was not found.")
    clip_path = resolve_clip_path(event.get("clip_path"))
    if clip_path:
        clip_path.unlink(missing_ok=True)
        clip_path.with_suffix(".json").unlink(missing_ok=True)
    repo.delete_event(event_id)


repo = get_repository()
st.title("Events")
events = repo.list_events()
categories = ["All", "Human", "Pet", "Vehicle", "Unknown"]
selected_category = st.segmented_control("Category", categories, default="All")
filtered = [
    event
    for event in events
    if selected_category == "All" or event["category"].title() == selected_category
]

if not events:
    st.info("No events yet. Analyse a video and its clips appear here.")
elif not filtered:
    st.info(f"No {selected_category.lower()} events found.")
else:
    list_column, detail_column = st.columns([4, 8], gap="medium")
    selected_id = st.session_state.get("selected_event_id")
    if selected_id not in {item["id"] for item in filtered}:
        selected_id = filtered[0]["id"]
        st.session_state.selected_event_id = selected_id

    with list_column:
        st.subheader(f"{len(filtered)} event(s)")
        for event in filtered:
            title = f"{event['category'].title()} · {event['zone'] or 'Whole frame'}"
            meta = f"{_local_time(event['created_at'])} · {event['duration']:.1f} s · {event['status']}"
            if st.button(
                f"{title}\n{meta}",
                key=f"select_event_{event['id']}",
                type="primary" if event["id"] == selected_id else "secondary",
                width="stretch",
            ):
                st.session_state.selected_event_id = event["id"]
                st.rerun()

    selected = next(item for item in filtered if item["id"] == selected_id)
    with detail_column:
        st.subheader(f"{selected['category'].title()} · {selected['zone'] or 'Whole frame'}")
        clip_path = resolve_clip_path(selected.get("clip_path"))
        if selected["status"] in {"saved", "cancelled"} and clip_path and clip_path.is_file():
            st.video(str(clip_path), alt=f"Annotated {selected['category']} motion event")
            if selected["status"] == "cancelled":
                st.caption("This is a partial clip from cancelled processing.")
            st.download_button(
                "Download clip",
                data=clip_path.read_bytes(),
                file_name=clip_path.name,
                mime="video/mp4",
                icon=":material/download:",
            )
        elif selected["status"] == "failed":
            st.error(selected["error_message"] or "The event failed.")
        elif selected["status"] == "cancelled":
            st.warning(selected["error_message"] or "The event was cancelled without a playable clip.")
        else:
            st.caption("The event clip is not available.")
        if selected.get("warning_message"):
            st.warning(selected["warning_message"])

        st.caption(
            f"Source: {selected['source_label']} · "
            f"{selected['duration']:.1f} seconds · "
            f"{selected['detection_count']} motion frames"
        )
        if selected.get("started_at") is not None:
            st.caption(
                f"Source range: {selected['started_at']:.1f}–{selected['ended_at']:.1f} seconds"
            )
        alerts = repo.list_alerts(selected["id"])
        if alerts:
            st.markdown("**Alerts and virtual light**")
            for alert in alerts:
                st.write(f"{alert['message']} · {_local_time(alert['created_at'])}")

        confirm_delete = st.checkbox("Confirm deleting this event and its clip", key=f"confirm_{selected['id']}")
        if st.button(
            "Delete event",
            icon=":material/delete:",
            disabled=not confirm_delete,
            key=f"delete_{selected['id']}",
        ):
            try:
                _delete_event(repo, selected["id"])
                st.session_state.pop("selected_event_id", None)
                st.rerun()
            except (OSError, ValueError) as exc:
                st.error(f"Could not delete the event: {exc}")
