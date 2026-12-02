# UI/UX Design

Screens: Overview; Analyse (source, settings, preview, start/cancel/progress); Monitor (stretch, explicit camera start); Events list; Event detail playback; Settings; Help/privacy.

States: empty, loading, processing, completed with/without events, cancelled, error. Clear messages and recovery. Controls accessible; colour not sole cue; preserve aspect ratio; no camera auto-start; settings associated with result; avoid unnecessary full paths.

Wireframe concept: nav/header; source and configuration row; video preview; status/progress; event list. Streamlit proposed; early spike for long-running processing and state.

## Analyse workflow

The Analyse page validates one selected video before enabling Start. It shows
available source metadata, groups common detection settings separately from
advanced settings, and locks source replacement while validation or analysis
is active. The reset action clears the selected source and session result, not
saved event clips.

The preview shows the latest processed frame with zone overlays; saved clips
are separately labelled as annotated. During a run, the page reports actual
stages, frame counts and measured processing speed. A frame percentage is an
estimate from video metadata, not a measure of output finalisation. Cancel
requests a safe stop and may take longer while a clip is being finalised.
Completed and cancelled results persist across page reruns and navigation
within the same session, but not across server restarts or new sessions.

The source timeline uses recorded clip start/end times, including pre-roll and
quiet frames, and is omitted when source duration is unavailable. These times
depend on video FPS metadata and are not guaranteed accurate for variable-frame-rate
footage. A link opens the existing Events page for saved clips.

## Event review

The Events page filters recorded categories and statuses, and selecting a row
opens its saved annotated clip and metadata. Category labels are shape-based
estimates, not confirmed identification. A clip can be downloaded; deletion
requires confirmation, and recording events cannot be deleted while active. Missing
or inaccessible clips are reported without exposing their server paths.

New analyses store a unique run ID and whether FPS timing was estimated.
When grouping and timing are known, the source timeline shows saved clip
ranges for the selected run, including pre-roll and quiet frames. Select a
bar or use the event list; zero-length ranges are shown as points and selected
through the list. Older events with unknown run identity or timing do not get
an inferred timeline. Video metadata and variable frame rates can still affect
timing accuracy.
