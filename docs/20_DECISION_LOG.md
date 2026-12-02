# Decision Log

Record ID/date/status/context/decision/alternatives/rationale/consequence/revisit. Preserve history.

D001 Proposed: Python, coursework fit; revisit brief. D002 Proposed: OpenCV, video processing; compatibility spike. D003 Proposed: Streamlit, rapid UI; test state/performance. D004 Proposed: SQLite metadata plus local files, privacy/simple; revisit concurrency. D005 Proposed: classical motion baseline, explainable; compare tests. D006 Proposed: file input first, reproducible; webcam after core. D007 Proposed: no facial recognition/cloud, minimise privacy/scope.

D001-D007 are proposals until the brief and technical spike validate.

D008 (2026-12-02, approved for optional implementation): Add a local webcam
Live monitor after the file-analysis and event-review flows. The user approved
this as an optional stretch and approved stacking it on UI-3; the official
assignment brief remains unverified. Use explicit start/stop, local OpenCV
capture, in-memory frames, existing detection/recording/storage, and no
browser-camera or cloud upload. Real hardware validation is still required;
this decision does not establish assignment or rubric compliance.
