# Bugs and defects

Each item was reproduced unless marked unverified. Test scripts used for the review were synthetic: a grey noisy frame with a white rectangle moving across it.

---

## BUG-01: Detection count is cumulative across events

- Priority: P1 · Effort: S · Rubric: Implementation
- Where: `cctv/pipeline.py`, the `detections` counter and `save_current()`

**Problem.** `detections` is one counter for the whole video. Each saved event stores the running total, so every event after the first reports too many detections.

**Evidence.** Two identical motions, 39 confirmed frames each. Event 1 stored 39. Event 2 stored 78.

**Acceptance criteria**
- [ ] Each event stores only the confirmed frames that fall inside its own clip.
- [ ] The two-event synthetic test stores equal counts for the two events.
- [ ] `PipelineResult.detections` still reports the total for the whole video.
- [ ] A regression test covers it (TEST-02).

**Approach.** Add an `event_detections` counter. Increment it next to `detections`. Pass it to `finalise_event` and reset it in `save_current()`.

---

## BUG-02: Clip starts late and has no pre-roll

- Priority: P1 · Effort: M · Rubric: Implementation
- Where: `cctv/motion.py`, `cctv/events.py`, `cctv/pipeline.py`

**Problem.** The confirmation count is applied twice. `MotionDetector.detect()` waits for `persistence_frames` frames, then `EventStateMachine.candidate()` waits for the same number again. The pipeline also writes nothing before the event starts, so the start of the movement is missing from the clip. A reviewer sees the person already inside the frame.

**Evidence.** Motion began at 2.0 s. The saved clip began at 2.2 s at 20 fps with default settings (3 confirmation frames).

**Acceptance criteria**
- [ ] The confirmation count applies once.
- [ ] The clip includes a configurable pre-roll (default 2 s) taken from before confirmation.
- [ ] `started_at` in the database matches the first frame in the clip.
- [ ] Synthetic test: the clip starts at or before the first moving frame.
- [ ] Pre-roll frames carry the timestamp overlay. Bounding boxes are optional on them.

**Approach.** Keep a `collections.deque(maxlen=int(pre_roll_seconds * fps))` of recent raw frames. When the event starts, write the buffer first, then continue. Call `state.candidate(1)` or drop the second counter.

---

## BUG-03: Cancel is not wired into the app

- Priority: P2 · Effort: M · Rubric: Implementation, Design
- Where: `app.py`, `cctv/pipeline.py`

**Problem.** `VideoPipeline.process()` accepts `cancel_check`, and `docs/08_UI_UX_DESIGN.md` plans a cancel button. `app.py` never passes `cancel_check` and has no cancel button. A long video cannot be stopped.

**Acceptance criteria**
- [ ] A cancel button is visible while a video is processing.
- [ ] Pressing it stops processing within one second and saves any open clip with status `cancelled`.
- [ ] The Events page shows the cancelled event with its message.
- [ ] No temp files or open writers are left behind.

**Approach.** Streamlit reruns the script when a button is pressed, which interrupts a running loop. Run `process()` in a worker thread, keep a `threading.Event` in `st.session_state`, pass `cancel_check=event.is_set`, and poll progress from a fragment. Spike this first. It is the riskiest UI change.

---

## BUG-04: Upload limit is 200 MB, not 2 GB

- Priority: P2 · Effort: S · Rubric: Implementation
- Where: `cctv/video.py` (`MAX_FILE_BYTES`), missing `.streamlit/config.toml`

**Problem.** The code accepts files up to 2 GB. Streamlit's default `server.maxUploadSize` is 200 MB (confirmed from `streamlit config show` on 1.67.0). Larger files are rejected by Streamlit before the app's own message can appear.

**Acceptance criteria**
- [ ] `.streamlit/config.toml` sets `maxUploadSize` to match the app limit, or the app limit is lowered to match Streamlit.
- [ ] The limit shown in help text matches the real limit.
- [ ] README setup notes mention it.

---

## BUG-05: Saved clips may not play in the browser (unverified)

- Priority: P1 · Effort: S to M · Rubric: Implementation
- Where: `cctv/pipeline.py`, `cv2.VideoWriter_fourcc(*"mp4v")`

**Problem.** `mp4v` is MPEG-4 Part 2. The review confirmed the clips decode with OpenCV. It did not test playback in a browser, and browsers commonly cannot play this codec, which would leave `st.video` blank on the Events page. The brief wants clips "for review", so playback in the app is part of the minimum.

**Acceptance criteria**
- [ ] Open the Events page in Chrome and Edge (the demo machine uses PowerShell, so Windows) and confirm a saved clip plays.
- [ ] If it does not, clips are re-encoded to H.264 (FEAT-07).
- [ ] The result is recorded in the testing doc.

---

## BUG-06: Failed uploads and failed events leave debris

- Priority: P3 · Effort: S · Rubric: Implementation
- Where: `app.py`, `cctv/pipeline.py`

**Problem.** `app.py` writes the upload to `data/uploads/` before validating it. A rejected file stays on disk. A failed event stores a `clip_path` that points to `failed.mp4`, which may not exist.

**Acceptance criteria**
- [ ] Rejected uploads are deleted.
- [ ] Failed events store `NULL` for `clip_path` when no file was written.
- [ ] Old uploads can be cleared from the app or are deleted after processing (user choice in settings).

---

## BUG-07: Sensitivity slider works backwards

- Priority: P2 · Effort: S · Rubric: Implementation, Design
- Where: `app.py` (slider), `cctv/motion.py` (`varThreshold`)

**Problem.** The slider is labelled "Sensitivity" and feeds MOG2 `varThreshold` directly. A higher `varThreshold` detects less. A user who raises sensitivity gets fewer detections.

**Evidence.** Object only 10 grey levels brighter than the background. Slider at 10: 1 clip. Slider at 24 and at 50: 0 clips. At +14 contrast, only slider 50 missed it. At +18 and above all three settings detected it.

**Acceptance criteria**
- [ ] Higher sensitivity detects more movement.
- [ ] The control uses plain labels (for example Low, Medium, High) or a 1 to 10 scale mapped to `varThreshold`.
- [ ] The mapping is documented in `docs/10_MOTION_DETECTION.md`.
- [ ] A test shows detections never decrease as sensitivity rises on a fixed faint-object clip.

**Approach.** Map level `s` in 1..10 to `varThreshold = 60 - 5 * s` (range 55 down to 10). Tune the numbers against the TEST-04 footage, not by feel.
