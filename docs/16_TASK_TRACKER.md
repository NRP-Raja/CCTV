# Task Tracker

Legend: ⬜ not started; 🟡 in progress; 🟢 done; 🔴 blocked. Done requires evidence.

Planning: DOC-01 verify brief/page refs; DOC-02 rubric map; DOC-03 sources; DOC-04 approve stack.
Phase 0: P0-01 environment; P0-02 folders; P0-03 deps/setup; P0-04 media ignore.
Phase 1: P1-01 upload validation; P1-02 metadata/frame loop; P1-03 preview; P1-04 cleanup tests.
Phase 2: P2-01 detector; P2-02 region/overlay; P2-03 settings; P2-04 baseline tests.
Phase 3: P3-01 state machine; P3-02 writer; P3-03 DB; P3-04 output/failure tests.
Phase 4: P4-01 dashboard; P4-02 progress/cancel; P4-03 playback; P4-04 UX states.
Phase 5: P5-01 ROI; P5-02 webcam; P5-03 person detector spike; P5-04 export/statistics; P5-05 simulated alert.
Evaluation/submission: P6-01 labelled clips; P6-02 tests; P6-03 metrics; P6-04 limitations; P7-01 report; P7-02 demo; P7-03 submission check.

Record commits, test commands, evidence and decisions per ticket.

## Implementation evidence

- P0-01/P0-03/P0-04: dependency setup and local-data ignore rules are documented in the README.
- P1-01/P1-02/P1-03: `cctv/video.py` validates input; `cctv/pipeline.py` decodes frames and reports progress.
- P2-01/P2-02/P2-03/P2-04: `cctv/motion.py` and `cctv/zones.py` implement MOG2, sensitivity, proportional area filtering, zones and persistence.
- P3-01/P3-02/P3-03: `cctv/pipeline.py`, `cctv/recorder.py` and `cctv/storage.py` implement event states, pre-roll, annotated clips, H.264 conversion when FFmpeg is available, metadata and migration.
- P4-01/P4-02/P4-03/P4-04: `app.py` and `app_pages/` provide analysis, cancellation, event review, zones, alerts and privacy/help.
- P5-01/P5-02/P5-05: named include/exclude zones, optional local webcam monitoring and simulated away-mode alerts are implemented. A trained person detector, exports and statistics remain unimplemented.
- P6-02: `tests/test_core.py` and `tests/test_app.py`; initial project run: `python -m pytest -q` — 16 passed. See UI-4 verification for the current full-suite result.
- P6-04: limitations and privacy are described in the README and Help page.

## Outstanding evidence

- DOC-01/DOC-02: verify the official assignment brief and map requirements/rubric; the brief is not available here.
- P6-01/P6-03: obtain labelled, consented footage and report measured detection/performance metrics.
- P7-01/P7-02/P7-03: complete the report, demo and submission checklist against the verified brief.

## UI-1 verification (pending review)

- UI1-01–UI1-04: single-source validation, lifecycle, progress, cancellation,
  session preview, source-time clip ranges and settings hierarchy implemented
  on `feat/UI1-analyse-workflow`.
- UI1-05 automated: `python -m pytest -q` — 27 passed. Compile and
  `git diff --check` also passed.
- Manual browser check: Windows, Python 3.13, Streamlit 1.67, VS Code
  integrated Chromium 150 at 1440 × 1100. Synthetic MP4 inputs, 160 × 120 at
  10 fps: 10-second motion, 8-second static, 16-second two-event and
  15-minute motion clips; plus an invalid MP4. Verified upload validation,
  short and long completion, two timeline segments, no-motion state,
  cancellation, rerun, source replacement, playback and retained preview.
  Staged upload directory was empty afterward.
- Screenshots: [two saved event ranges](evidence/ui1/multiple-events.png) and
  [cancelled analysis](evidence/ui1/cancelled.png). No private footage was used.
- Limitations: cancellation waits for any ongoing clip finalisation; frame
  counts and source timing rely on video metadata. Real-world detection
  accuracy and assignment-brief compliance remain unverified.

## UI-2 verification (pending review)

- UI2-01–UI2-04: selectable event review, category/status filters, saved clip
  playback, safe deletion and source-time clip timeline implemented on
  `feat/UI2-events-review`. New run IDs and timing flags are stored without
  guessing historical values.
- Automated: `python -m pytest -q` — 37 passed; syntax compilation and
  `git diff --check` passed. Tests include legacy migration, repeated filenames,
  estimated FPS, filters, missing clips and deletion containment.
- Synthetic browser check: Windows, Python 3.13, Streamlit 1.67, VS Code
  integrated Chromium 150, 791 × 483 viewport. A 12-second, 160 × 120, 10-fps
  source produced two events; selecting a timeline bar opened the other saved
  clip. Playback advanced and the decoded browser frame contained green overlay
  pixels. Confirmed deletion reached one-event and empty states. A two-minute
  synthetic source displayed its 120-second timeline and recorded source range.
  A synthetic zero-length metadata fixture displayed as a point.
- Standalone headless Chrome 158.0.8127.38 and Edge 158.0.4370.45: timeline
  selection and clip playback passed; downloaded bytes matched the saved
  annotated file. The integrated browser did not expose a Playwright download
  event. Refreshing a nested page produced Streamlit health/host-config 404s
  in its console, although the page loaded; root navigation worked. No
  private footage was used.

## UI-3 verification (pending review)

- UI3-01–UI3-03: adaptive Streamlit grids on Analyse, Events and Zones; long
  event labels wrap; media uses the available panel width; native sidebar
  navigation collapses on narrow viewports. No custom CSS was added.
- Automated: `python -m pytest -q` — 37 passed.
- Manual responsive check: Windows, VS Code integrated Chromium 150.0.7871.250.
  At 360, 390, 768, 1024 and 1440 px, Analyse, Events and Zones all had
  `documentElement.scrollWidth === innerWidth`; no visible main-page controls
  extended beyond the viewport. The selected-event player container fit at
  each width (approximately 318, 348, 726, 554 and 469 px respectively).
  At 360 px, the sidebar collapsed and could be expanded to reach all four
  navigation links.
- Limitation: the selected synthetic event referenced a clip returning HTTP
  404, so this responsive check confirms the player container dimensions, not
  playback. UI-2 playback evidence is recorded above. No private footage was
  used.

## UI-4 verification (manual hardware check pending)

- UI4-01/UI4-02: explicit local-camera start/stop, camera index selection,
  active status, watchdog/navigation cancellation, latest-frame queue and
  existing detector/event-recorder reuse are implemented on
  `feat/UI4-local-webcam`, stacked on UI-3. Camera access is local to the
  Streamlit host; no browser camera or camera-footage upload is used.
- Automated: `python -m pytest -q` — 45 passed. The added tests cover camera
  backend fallback, frame replacement, startup failure cleanup, pipeline
  failure/cancellation, saved partial clips, no camera opening on page load,
  reported start failure and navigation cancellation.
- `python -m compileall -q cctv app_pages tests` and `git diff --check` passed.
- Manual hardware run (at least 60 seconds), stop during motion/idle, and
  physical-camera release have not been verified. No physical camera was
  opened during automated checks. Do not claim real-hardware stability or
  assignment-brief compliance.
