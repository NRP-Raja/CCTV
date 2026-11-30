# System Design

Workflow: choose input → validate/open → read frame → prepare → detect → filter/temporal confirmation → update event state → annotate → write if recording → loop or stop → release → persist summary.

Event states: IDLE, MOTION_CANDIDATE, RECORDING, POST_EVENT, FINALISING, SAVED; failure/cancel terminal states. Proposed trigger requires motion persistence; keep recording through motion and configurable quiet interval. Pre-event buffer and merging are stretch. Test boundaries.

Errors: unreadable/empty source reports clearly; camera unavailable returns to source; disk/writer failure marks incomplete; cancel releases resources. UI must not claim success falsely.
