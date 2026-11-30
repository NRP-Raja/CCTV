# Testing and evaluation

The rubric gives 10 marks to evaluation. The top band is a "comprehensive test plan and various testing conditions that match the application scenario". The repo has `docs/14_TESTING_AND_EVALUATION.md` (a plan with scenarios T01 to T15 and metrics) and 6 unit tests that pass. It has no results.

What exists today: `tests/test_core.py` covers missing and wrong-extension files, a synthetic valid video, state transitions, repository persistence and one pipeline run on a synthetic video.

---

## TEST-01: Strengthen the pipeline test

- Priority: P1 · Effort: S

**Problem.** `test_pipeline_processes_synthetic_video` accepts `completed` or `cancelled` and never checks that a clip was written. A pipeline that saves nothing would pass.

**Acceptance criteria**
- [ ] Asserts status is `completed`.
- [ ] Asserts exactly one clip exists, opens, and has more than zero frames.
- [ ] Asserts the clip contains annotation pixels (green box or banner).
- [ ] Asserts the database row matches the clip (status, duration, path).

---

## TEST-02: Regression tests for known bugs

- Priority: P1 · Effort: S

**Acceptance criteria**
- [ ] Two-event video: event detection counts are equal (BUG-01).
- [ ] Clip start is at or before the first moving frame (BUG-02).
- [ ] Faint-object clip: detections do not fall as sensitivity rises (BUG-07).
- [ ] Cancel mid-video saves the open clip as `cancelled` (BUG-03).

---

## TEST-03: Synthetic scenario suite (T01 to T15)

- Priority: P1 · Effort: M

**Problem.** The plan lists 15 scenarios. Only a few have a test.

**Acceptance criteria**
- [ ] A helper in `tests/` generates synthetic clips for static scene, moving subject, tiny noise, motion ending, motion to end of file, two events, brightness ramp, camera shake and zone cases.
- [ ] One automated test per scenario, mapped to its T-number in a table.
- [ ] Scenarios needing real footage (T06, T07 on real scenes) are marked and covered by TEST-04 and TEST-06.
- [ ] A results table is written into `docs/14_TESTING_AND_EVALUATION.md` with date, command and pass or fail.

The review run already confirmed these on synthetic video: static scene gives 0 events, person-sized object gives 1, tiny 8 by 8 object is ignored, two separate motions give 2 clips, motion running to the end of the file still saves, a corrupt file is rejected with a clear message.

---

## TEST-04: Labelled footage and ground truth

- Priority: P1 · Effort: L

**Problem.** There is no real footage and no ground truth, so precision and recall cannot be computed.

**Acceptance criteria**
- [ ] 6 to 10 short clips (30 to 120 seconds) covering person, pet, vehicle, empty scene, lighting change, shadows, and moving foliage or curtains.
- [ ] Sources are consented, own, or public datasets with a licence checked and recorded (for example CDnet 2014, licence to be verified).
- [ ] A `ground_truth.csv` with clip, start second, end second and category for each real event.
- [ ] A matching rule written down, for example a detected event is a true positive if it overlaps a ground-truth interval by at least 50% or lies within 1 second of it.
- [ ] Footage is never committed. `data/README.md` records each source and licence.

---

## TEST-05: Metrics script

- Priority: P1 · Effort: M
- Depends on: TEST-04

**Acceptance criteria**
- [ ] A script runs the pipeline over all labelled clips and writes a CSV.
- [ ] Reports true positives, false positives, false negatives, precision, recall and F1 per clip and overall.
- [ ] Reports false alarms per minute of footage.
- [ ] Reports latency: time from motion onset to clip start.
- [ ] Reports processing speed in frames per second, with the machine specs.
- [ ] Reports category confusion matrix once FEAT-02 exists.
- [ ] Runs a sweep of sensitivity and minimum area and plots precision against recall, to show the trade-off the rubric asks for ("statement of compromise").
- [ ] Charts are saved as images for the report.

---

## TEST-06: Robustness conditions

- Priority: P2 · Effort: M

**Acceptance criteria**
- [ ] Gradual and sudden brightness change (T06): false alarms per minute recorded.
- [ ] Camera shake of a few pixels (T07): recorded.
- [ ] Soft shadows. The detector marks shadows in MOG2 and the threshold at 200 removes them. Confirm this on a real shadow clip.
- [ ] Sensor noise at three levels.
- [ ] Moving background (leaves, curtain, TV).
- [ ] Each result links to a limitation sentence in `docs/19_RISKS_AND_LIMITATIONS.md`.

---

## TEST-07: Usability test with real users

- Priority: P2 · Effort: M
- Rubric: "good functional and usability testing"

**Acceptance criteria**
- [ ] 3 to 5 participants, consented, anonymous.
- [ ] Tasks: load a video, change sensitivity, set a zone, find an event, play its clip, read the category.
- [ ] Record time per task and errors. Add the 10-item System Usability Scale questionnaire.
- [ ] Findings and the changes made because of them go in the report.

---

## TEST-08: UI smoke test

- Priority: P3 · Effort: S

**Acceptance criteria**
- [ ] A test using Streamlit's `AppTest` loads `app.py` and opens each page with no exception. The review already ran this by hand and all three pages loaded cleanly.
- [ ] The upload path stays covered through the pipeline tests.

---

## TEST-09: Performance at real resolutions

- Priority: P2 · Effort: S

**Problem.** The review measured 1,200 frames at 320 by 240 in 1.8 seconds. That says little about 720p or 1080p.

**Acceptance criteria**
- [ ] Frames per second at 480p, 720p and 1080p on the demo machine.
- [ ] A note on whether live input (FEAT-06) can keep up, and a downscale option if it cannot.
- [ ] Values go into the evaluation table.

---

## TEST-10: Continuous integration

- Priority: P3 · Effort: S

**Acceptance criteria**
- [ ] A GitHub Actions workflow installs `requirements/requirements.txt` and runs `python -m pytest -q` on each push.
- [ ] Badge in the README (optional).
