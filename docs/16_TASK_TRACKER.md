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

- P0-01/P0-03: Python environment and pinned dependencies in `requirements/requirements.txt`.
- P0-04: local media, clips and SQLite database patterns are ignored by Git.
- P1-01/P1-02/P1-03: `cctv/video.py` and `cctv/pipeline.py` implement validation, decode and frame preview.
- P2-01/P2-03: `cctv/motion.py` implements MOG2 filtering with sensitivity, minimum area and persistence settings.
- P3-01/P3-02/P3-03: `cctv/events.py`, `cctv/pipeline.py` and `cctv/storage.py` implement event states, MP4 output and SQLite metadata.
- P4-01/P4-03: `app.py` provides Analyse, Events and Privacy/Help screens.
- P6-02: focused core tests are in `tests/test_core.py`; run `python -m pytest -q`.
- P6-03/P6-04: evaluation metrics and limitations remain to be completed with labelled footage and measured evidence.
