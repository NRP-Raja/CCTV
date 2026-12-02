# UI Roadmap — Phases 1–4

**Status:** UI-1–UI-3 implemented; UI-4 optional local-camera implementation is automated-test verified, with physical-camera validation still pending.
**Scope:** UI improvements from manual review, building on the existing analysis and event pipeline.  
**Out of scope:** Phase 5 deployment/Railway — deliberately parked.  
**Before assignment-dependent coding:** Confirm the official brief and requirements; treat the current repository as the source of truth. UI-4 was approved as an optional local stretch; do not claim assignment compliance. Do not rewrite functioning pipeline logic without evidence.

## Goal and order

| Phase | Focus | Priority | Exit condition |
|---|---|---|---|
| UI-1 | Analyse: single upload + processing states | P1 | One video can be selected, processed, cancelled, and result remains visible |
| UI-2 | Events: playback + event details + timeline | P1 | Saved event clips can be reviewed and their time ranges understood |
| UI-3 | Responsive layout | P1 | Main flows usable on desktop, tablet and phone widths |
| UI-4 | Live webcam monitoring | P2 / assignment-dependent | Camera explicitly starts/stops; detected movement produces saved events |

Recommended order: UI-1 → UI-2 → UI-3 → optional UI-4. UI-4 is implemented as a local stretch feature; the official brief remains unverified, so do not claim assignment compliance.

---

# UI-1 — Analyse page redesign

**Purpose:** Make the upload and processing workflow simple and trustworthy. Only one source video may be selected/processed at a time.

### Tickets

#### UI1-01 — Single-video selection
- [ ] Use a single-file uploader, not multi-upload.
- [ ] Remove/avoid a plus affordance that implies batch uploads.
- [ ] Show filename, size, duration, resolution, FPS and validation status when available.
- [ ] Reject unsupported, corrupt, empty, or over-limit files with clear messages.
- [ ] Do not begin analysis until the user presses Start.
- [ ] While processing, disable changing/removing the source except through an explicit cancel/reset flow.
- [ ] On replacing a file after completion, clear stale preview, progress, and result state.

**Acceptance:** UI cannot queue multiple files. A second upload cannot silently overwrite the active job. Validation is tested for valid and invalid files.

#### UI1-02 — Processing lifecycle and progress
Show explicit stages, not a spinner with no explanation:
1. Validate source
2. Analyse frames
3. Save event clips
4. Finalise output / verify playback
5. Complete, cancelled, or failed

- [ ] Show determinate progress only when total frame count is known and progress is reliable.
- [ ] Percentage = processed frames / total frames; do not report 100% before finalisation.
- [ ] During finalisation, show an indeterminate stage or honest status text.
- [ ] Show processed/total frames, video-time position, elapsed time, event count, and FPS when available.
- [ ] ETA only when the estimate is stable; otherwise omit it.
- [ ] Update UI without blocking or starting duplicate processing on Streamlit reruns.
- [ ] Add Cancel; cancellation must request the worker to stop safely and close resources.
- [ ] Preserve terminal status and error detail until user resets or selects another file.

**Acceptance:** Start/cancel/re-run tests show no duplicate jobs, stuck spinner, leaked writer, or misleading completed status.

#### UI1-03 — Persistent preview/result panel
- [ ] Keep the preview area visible before, during, and after processing.
- [ ] Before start: useful empty/selected-source state.
- [ ] While processing: loading/progress indicator and latest annotated frame where supported.
- [ ] After completion: preview remains; show summary and event count.
- [ ] Show a motion timeline/segments when the source duration and event timestamps are available.
- [ ] Provide a clear action to open Events/review saved clips.
- [ ] Failure/cancel states include a recovery action.

**Acceptance:** Preview does not disappear when the processing state changes; completed output can be reviewed without re-uploading.

#### UI1-04 — Detection settings hierarchy
- [ ] Group commonly used controls in a compact Detection card.
- [ ] Keep advanced controls collapsed or separated.
- [ ] Include units and plain language.
- [ ] Keep settings stable across reruns; no accidental reset.
- [ ] Do not change detector semantics in a visual-only ticket.

#### UI1-05 — UI1 verification
- [ ] Tests for upload validation, progress state transitions, cancellation and reset.
- [ ] Run full test suite.
- [ ] Manual smoke test: short video, long video, invalid video, cancel, rerun, no-motion clip, multiple events.
- [ ] Record screenshots and a brief test log in project evidence; never use private footage without consent.

---

# UI-2 — Events page review experience

**Purpose:** Make saved event clips the core review workflow. The page should help a user answer *what happened, when, and where in the source video?*

### Tickets

#### UI2-01 — Event list and selection
- [ ] Replace a long stack of expanders with a list/grid of selectable event rows/cards.
- [ ] Show category/label, date/time, duration, source filename, and status.
- [ ] Show thumbnail if one exists; do not block the feature on thumbnails.
- [ ] Filters for available categories/statuses; only show categories the application actually records.
- [ ] Empty state links to Analyse.
- [ ] Failed/cancelled entries display status and explanation, not a broken player.

#### UI2-02 — Event detail and clip playback
- [ ] A selected event opens a detail panel.
- [ ] Player uses the saved annotated clip (green motion bounding boxes where the pipeline generated them).
- [ ] Show event ID, start/end source time, duration, category/zone if stored, detection count and processing status.
- [ ] Show original source name and clip path only as safe display metadata—not raw server paths.
- [ ] Playback failure offers a useful message and download/retry option when applicable.
- [ ] Download and delete controls have clear confirmation and safe handling.
- [ ] Never claim a category is AI-confirmed if it is heuristic.

#### UI2-03 — Source motion timeline
- [ ] Draw a timeline based on actual saved source timestamps/event metadata.
- [ ] Mark all known events; highlight selected event.
- [ ] Show source duration and formatted time labels.
- [ ] If the clip-player time is compatible, clicking an event segment selects/jumps to it; otherwise selection must still open that event clip.
- [ ] Do not fabricate timeline segments from clip duration or event counts.
- [ ] Display unavailable/unknown timestamp states honestly.

#### UI2-04 — Review usability and state
- [ ] Selecting another event updates details/player reliably.
- [ ] Filter changes do not lose selection unexpectedly; if selected event is filtered out, clear selection gracefully.
- [ ] Loading, no events, missing clip, deleted clip, failed clip and success states are covered.
- [ ] Keep actions accessible and keyboard-operable where Streamlit permits.

#### UI2-05 — UI2 verification
- [ ] Tests for selection, filters, event metadata, missing/deleted clip and timeline mapping.
- [ ] Manual test with 0, 1 and multiple events; different event statuses; a long source; playback on Chrome and Edge.
- [ ] Confirm the green overlay is present in the generated file, not merely in the preview.
- [ ] Run the full test suite and record evidence.

---

# UI-3 — Responsive design

**Purpose:** Make the existing and newly redesigned flows usable at narrow widths without creating a separate mobile product.

### Tickets

#### UI3-01 — Layout breakpoints
- [ ] Desktop: sidebar navigation and two-column Analyse/Events layout where space allows.
- [ ] Tablet: reduce gaps, stack panels when needed.
- [ ] Phone: sidebar becomes collapsible navigation; main content single-column.
- [ ] Avoid fixed-width video, cards, and tables that overflow.

#### UI3-02 — Mobile interaction
- [ ] Upload, Start, Cancel, filter and review actions remain reachable.
- [ ] Buttons and controls have touch-friendly spacing.
- [ ] Detection settings can collapse.
- [ ] Timeline may scroll horizontally; provide labels and avoid tiny controls.
- [ ] Event rows/cards stack and player fits the screen.
- [ ] Use responsive images/video, no forced desktop aspect-size overflow.

#### UI3-03 — Visual/accessibility check
- [ ] Maintain contrast and readable text sizes.
- [ ] Status is not communicated only by colour.
- [ ] Focus/keyboard interaction remains visible.
- [ ] Respect reduced-motion preference where custom motion is used.
- [ ] Test at approximately 360 px, 390 px, 768 px, 1024 px and 1440 px widths (record actual browser/device).

**Acceptance:** No horizontal page overflow in primary flows; user can complete Analyse and Events on a narrow viewport.

---

# UI-4 — Live camera monitoring (assignment-dependent)

**Purpose:** Optional local live input. The implementation is a stretch feature; the official assignment brief remains unverified, so this does not establish rubric compliance.

### Architecture decision first
- Local Streamlit/OpenCV capture can access a camera attached to the machine running the app.
- A Railway-hosted server cannot directly access the user's laptop camera. Browser-camera capture requires a client-side camera permission flow/WebRTC or a separate camera stream source. Phase 5 deployment remains parked.
- Prefer a local webcam prototype for coursework/demo unless the brief requires hosted camera access.

### Tickets

#### UI4-01 — Camera source and explicit controls
- [x] Camera selection if supported.
- [x] Camera does not start on page load.
- [x] Explicit Start monitoring / Stop monitoring.
- [x] Clear live/idle/error indicator and privacy notice.
- [x] Camera is released on Stop, error, page/session shutdown as far as framework allows.

#### UI4-02 — Reuse detection pipeline
- [x] Reuse the existing detector/event recorder where feasible; avoid a parallel implementation.
- [x] Handle frames without a known total count; show elapsed monitoring time, FPS, event count and state instead of fake percentage.
- [x] Use configurable quiet-period logic to close clips.
- [x] Save annotated event clips and metadata into Events.
- [x] Stop finalises any active event safely.
- [x] Handle unavailable camera, permission denied, camera busy and frame read failure.

#### UI4-03 — Privacy and performance
- [x] Camera indicator is always visible while active.
- [x] Document whether frames are stored, where, and for how long.
- [x] No camera starts automatically or uploads footage silently.
- [ ] Test at least a 60-second run; measure FPS/dropped frames and stability.
- [ ] Test stop during motion and idle with a physical camera.
- [x] Do not commit camera footage, clips, database or credentials.

**Acceptance:** A consented test run starts only by user action, detects motion, saves a reviewable clip, and stops/releases the camera without crashing.

Automated tests cover lifecycle and mocked-camera cases. Physical-camera
acceptance remains pending; see the UI-4 verification entry in the task tracker.

---

# Definition of done for each phase

- Ticket acceptance criteria checked against implementation.
- Tests added/updated and full suite passes.
- Manual smoke test performed and evidence captured.
- No unrelated refactor or hidden scope expansion.
- Docs/task tracker updated with status, commit, test command and evidence.
- Changes are on a feature branch and reviewed before merging.
- No claim of deployment, evaluation or rubric compliance without evidence.

## Dependencies and risks

- UI-1 cancellation/progress may require worker/thread state; prototype safely before styling.
- UI-2 timeline relies on real event timestamps and storage schema; inspect before changing.
- UI-3 may require CSS and Streamlit-version-specific selectors; isolate styles and test after version changes.
- UI-4 relies on the frame-source abstraction and resource lifecycle. It is optional until the brief is checked.
- Do not begin Railway/deployment Phase 5 during this roadmap.