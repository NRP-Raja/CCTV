# Technical debt

Small code-health items. None blocks the brief by itself. TECH-03 and TECH-06 unblock features, and TECH-06 also makes the pipeline easier to explain in a viva.

---

## TECH-01: Upload handling reads the file into memory twice

- Priority: P3 · Effort: S
- Where: `app.py`

`uploaded.getvalue()` is called once for the hash and once to write the file. For a large video that doubles memory use.

**Acceptance criteria**
- [ ] Write the upload to disk in chunks and hash as it goes, or use `getbuffer()` once.
- [ ] Memory use stays flat for a 500 MB file (measure, do not assume).

---

## TECH-02: Settings validation, units and unused table

- Priority: P3 · Effort: S
- Where: `cctv/config.py`, `cctv/storage.py`

**Problems**
- `DetectionSettings` has no validation. A caller can pass a negative area or zero persistence.
- `min_area` is in pixels, so the same value means different things at 480p and 1080p.
- The `app_settings` table is created but nothing reads or writes it.

**Acceptance criteria**
- [ ] `__post_init__` checks ranges and raises `ValueError` with a plain message.
- [ ] Minimum area can be set as a percentage of the frame. The pipeline converts it to pixels per video.
- [ ] Either remember last-used settings in `app_settings` or drop the table and its mention in `docs/13_DATABASE_DESIGN.md`.

---

## TECH-03: Database schema changes and migration

- Priority: P2 · Effort: M
- Where: `cctv/storage.py`

New features need columns: `category`, `zone`, `thumbnail_path`, `source_duration`, `pre_roll_seconds`, and an `alerts` table for FEAT-03. `started_at` and `ended_at` are text holding seconds; they should be numbers.

**Acceptance criteria**
- [ ] A `schema_version` check and a small migration step, so an existing `data/cctv.sqlite3` does not break.
- [ ] `started_at` and `ended_at` stored as `REAL` seconds in source time.
- [ ] `status` CHECK constraint updated if new states are added.
- [ ] Tests for a fresh database and for migrating the current schema.
- [ ] `docs/13_DATABASE_DESIGN.md` matches.

---

## TECH-04: Split requirements and finalise pins

- Priority: P3 · Effort: S
- Where: `requirements/requirements.txt`

The file says "Candidate dependencies; pin versions after compatibility tests." All pinned versions resolve (checked with a dry-run install). `pytest` is a development tool in a runtime list.

**Acceptance criteria**
- [ ] `requirements.txt` for runtime and `requirements-dev.txt` for pytest and any plotting libraries used by evaluation scripts.
- [ ] The "candidate" comment is replaced by the date the pins were tested and the Python version used.
- [ ] README setup shows both.

---

## TECH-05: Logging and error reporting

- Priority: P3 · Effort: S
- Where: `app.py`, `cctv/pipeline.py`

`app.py` catches `Exception` and shows the message. Nothing is logged. A failure during a demo leaves no trace.

**Acceptance criteria**
- [ ] Use Python `logging` with a file under `data/`.
- [ ] The user sees a short plain message. The log has the traceback.
- [ ] Log lines for event start, event saved, alert sent.

---

## TECH-06: Split `VideoPipeline.process()` and add a frame-source interface

- Priority: P2 · Effort: M
- Where: `cctv/pipeline.py`

`process()` is about 150 lines with an inner function and several `nonlocal` variables. That is hard to test and hard to explain. It also opens the video file itself, so a webcam cannot use it.

**Acceptance criteria**
- [ ] A `FrameSource` interface with a file implementation now and a webcam implementation later (FEAT-06).
- [ ] The event recording logic moves into its own class (`EventRecorder`) with `start`, `write`, `finish`.
- [ ] `process()` reads in under 50 lines and each piece has a unit test.
- [ ] Behaviour is unchanged: all existing tests and TEST-01 to TEST-03 still pass.
- [ ] The author can describe each class in one sentence (DOC-09).
