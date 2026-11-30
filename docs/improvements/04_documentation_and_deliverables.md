# Documentation and deliverables

The brief lists seven deliverables: literature review, design specification, minimum specification, additional features, a discussion of how selected features were implemented, testing and evaluation, and a 5-minute demo video. The repo has 22 planning documents totalling about 2,400 words. They are plans with "verify" notes, not finished content. The research file is 104 words with no sources. There are no wireframe, architecture or flowchart images.

Problem analysis and literature review, design, and report quality carry 50 of 100 marks between them.

---

## DOC-01: Literature review and existing solutions

- Priority: P1 · Effort: L · Rubric: Problem analysis and literature review (20)

**Acceptance criteria**
- [ ] Covers background subtraction and motion detection, shadow and lighting problems, object classification (classical and learned), video compression for review and sharing, and domestic CCTV privacy.
- [ ] Compares existing products and tools, for example consumer smart cameras and open-source systems such as Frigate, Motion and ZoneMinder. Check each claim against its own documentation.
- [ ] Each source has verified authors, year, title and DOI or URL. Nothing is cited from memory.
- [ ] A critical section states practical limits and the compromise this project makes (accuracy against explainability, local processing against cloud features, false alarms against missed events).
- [ ] Requirements are tied back to the gaps found.
- [ ] Referencing style is consistent.

**Candidate sources to verify before citing** (not yet checked): Zivkovic on the adaptive Gaussian mixture model behind OpenCV's MOG2; Dalal and Triggs on HOG people detection; a computer vision textbook such as Szeliski; OpenCV documentation pages for the exact functions used; UK Information Commissioner's Office guidance on domestic CCTV. Add peer-reviewed work from the university library databases. The brief sets no source count. A reasonable target is 10 to 15.

---

## DOC-02: Design pack

- Priority: P1 · Effort: M · Rubric: Design (20)

**Problem.** The brief asks for "user interface (e.g., wireframe) and functional description (e.g., architecture, flowchart)". The docs describe these in a paragraph each.

**Acceptance criteria**
- [ ] Wireframes for every screen, taken from `05_ui_design_unslop.md`, as images.
- [ ] Architecture diagram: `app.py`, `pipeline`, `video`, `motion`, `events`, `storage`, plus the new `alerts`, zones and category modules.
- [ ] Flowchart of the per-frame loop: read, detect, confirm, record, post-event wait, save.
- [ ] State diagram matching `cctv/events.py` (IDLE, MOTION_CANDIDATE, RECORDING, POST_EVENT, FINALISING, SAVED, FAILED, CANCELLED).
- [ ] Entity diagram for the SQLite schema, including new columns.
- [ ] Docs 05, 07, 08, 09, 10, 11 and 13 updated so they describe the code as built.
- [ ] Design choices state which media technology is used where (colour conversion, blur, background model, morphology, contours, compression) and why.

**Approach.** Mermaid diagrams in Markdown render on GitHub. Export PNGs for the Word report.

---

## DOC-03: Requirements traceability against the brief

- Priority: P1 · Effort: S · Rubric: Problem analysis

**Problem.** `docs/01_ASSIGNMENT_REQUIREMENTS.md` still says "Verify brief" for BR-01 to BR-03.

**Acceptance criteria**
- [ ] Each requirement has a status, evidence (test name or screenshot) and brief page reference.
- [ ] The scenario items (zones, categories, IoT) are listed as requirements with their status.
- [ ] The README's "working rubric" note is replaced with the confirmed one: implementation 40, problem analysis and literature review 20, design 20, evaluation 10, report 10.
- [ ] Two brief details are confirmed on NILE. First, the PDF's minimum specification list shows an empty bullet where text did not extract. Second, the PDF header says AS1 while the submission path names "Assessment 2". Confirm which submission link is correct.

---

## DOC-04: Generative AI acknowledgement

- Priority: P1 · Effort: S

**Problem.** The brief applies Category 2 (assistive use). Use must be acknowledged. `docs/21_AI_USAGE_AND_REFERENCES.md` is an empty template.

**Acceptance criteria**
- [ ] A dated log of each use: tool, purpose, what was used or adapted, how it was checked.
- [ ] Entries for the 30 November 2026 code review, the improvement tickets in this folder and the UI design spec.
- [ ] The UI spec follows the unslop method by Damir Sokolovsky (@heydamir), CC BY 4.0. Keep that credit in the repo and report.
- [ ] The acknowledgement text follows the University of Northampton GenAI guidance linked from the brief (steps 2 and 3 there).
- [ ] The acknowledgement appears in the report as well as the repo.

---

## DOC-05: Refresh README and task tracker

- Priority: P1 · Effort: S

**Acceptance criteria**
- [ ] README "Current state" line no longer says "documentation scaffold committed".
- [ ] README lists what works, what is planned, and how to run and test.
- [ ] `docs/16_TASK_TRACKER.md` statuses and evidence match the code. It lists P4-02 (progress and cancel) and P5-* tickets with no status.
- [ ] A link to this folder from `docs/README.md`.

---

## DOC-06: Report

- Priority: P1 · Effort: L · Rubric: Report quality (10), plus every other criterion
- Format: Word document (the brief names Word documents, `.py` files and video files)

**Acceptance criteria**
- [ ] Sections in this order: introduction and problem, literature review and existing solutions, requirements and compromises, design, implementation of selected features, testing and evaluation, conclusions with limitations and proposed improvements, references, GenAI acknowledgement.
- [ ] Deliverable 5 is met: pick the most important features and explain how each was built, with short code excerpts and why.
- [ ] Graphs, tables and screenshots come from real runs (TEST-05, TEST-06, TEST-07).
- [ ] Limitations are stated directly, with the numbers behind them.
- [ ] A mapping table from brief requirement to section and evidence.
- [ ] Turnitin similarity checked before submission.

---

## DOC-07: Five-minute demo video

- Priority: P1 · Effort: M

**Acceptance criteria**
- [ ] Script based on `docs/18_DEMO_VIDEO_PLAN.md`, updated for the final features.
- [ ] Shows import, settings, zone, processing, annotated clip, category label, simulated light or alert, the event list, and one honest limitation.
- [ ] Runs 5 minutes or under. Audio and text are readable.
- [ ] Footage is synthetic, licensed or consented.
- [ ] Link access is tested from an account that does not own the video. The brief says access must be granted.
- [ ] A backup copy of the video file is kept.

---

## DOC-08: Code source references

- Priority: P2 · Effort: S

**Acceptance criteria**
- [ ] Any code adapted from GitHub, Stack Overflow or documentation has a comment with the source and is in the reference list.
- [ ] The OpenCV tutorial pages used for MOG2 and contours are cited.

---

## DOC-09: Viva preparation

- Priority: P1 · Effort: M

The brief says students who cannot demonstrate understanding of their work will not pass, and a poor demo or viva can lower other marks.

**Acceptance criteria**
- [ ] One page per module (`video`, `motion`, `events`, `pipeline`, `storage`, plus new modules) in plain words: what it does, why it is built that way, what each parameter changes.
- [ ] Short answers ready for these questions: why background subtraction and not frame differencing, what `varThreshold` does, why blur and morphology, why a state machine, what happens on a corrupt file, what the limits are.
- [ ] The author can run the app, change a setting and explain the effect on a clip without notes.
- [ ] A live walkthrough rehearsed once on the demo machine.

---

## DOC-10: Submission checklist

- Priority: P1 · Effort: S

**Acceptance criteria**
- [ ] Deadline in the calendar: 24 January 2027, 17:00 UK time.
- [ ] Submit on NILE under the link the brief names (see DOC-03 about "Assessment 2").
- [ ] Files: Word report, `.py` files (zipped if NILE needs it), demo video link or file with access granted.
- [ ] Turnitin receipt or green banner saved as proof.
- [ ] A trial upload at least one week before the deadline.
- [ ] No footage, clips or database files in the submission.
- [ ] Remember the penalties: late within 7 days is capped at 40%, later than 7 days fails.
