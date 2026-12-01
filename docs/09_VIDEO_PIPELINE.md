# Video Pipeline

MVP local file; webcam later. Actual formats depend on verified codecs, not extension. Validate path/size; open capture/check; read dimensions/FPS/frame count; decode frames; preserve aspect; prepare detector input; timestamp; detect; annotate; preview/write; release in guaranteed cleanup. FPS may be invalid—document fallback or reject uncertain timing. Separate source time and wall-clock. Avoid loading entire video. Measure throughput; preview can be throttled.

Choose tested codec/container; check writer opened; release; reopen output. Test synthetic static/motion/light-change/shake and varied resolution/FPS. Use consented/licensed clips.

## UI-1 lifecycle

The selected upload is copied to a uniquely named temporary file for
validation and removed afterward; analysis stages a separate uniquely named
copy and removes it when the worker finishes. Validation and analysis run in
the background. Source changes and reset are disabled until the active worker
has stopped and cleaned up.

Progress snapshots distinguish frame analysis, recording, saving, clip
finalisation and terminal states. The frame total comes from the source
metadata and may be inaccurate; the UI labels the percentage as an estimate
and does not show 100% during processing. A missing or invalid FPS falls back
to 25 for timing and is explicitly labelled as estimated; source duration and
timeline are not presented as known in this case. Last-frame preview and
terminal result remain available in the active Streamlit session.

Cancellation is cooperative between frame reads and while copying uploads.
An in-progress clip finalisation or FFmpeg conversion is allowed to finish
before the worker exits. The application cannot guarantee cleanup after an
abrupt server or operating-system termination.

## UI-2 event metadata

Each analysis run now supplies a unique ID and an FPS-fallback flag when
creating events. Events from the same run can therefore share a source
timeline without grouping by filename. Existing database rows are migrated
with unknown values for these fields; neither their run identity nor timing
reliability is reconstructed. The timeline represents recorded clip ranges,
not inferred motion intervals.
