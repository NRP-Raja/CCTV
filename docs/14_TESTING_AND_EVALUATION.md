# Testing and Evaluation

Unit: preprocessing, filters, timestamps, state machine, path generation. Integration: decoder→detector→annotation→writer→DB. UI/manual: upload, settings, progress, cancellation, review. Regression: fixed synthetic clips. Safety: malformed input and resource release.

| ID | Scenario | Expected |
|---|---|---|
| T01 | valid clip | opens/processes |
| T02 | invalid file | clear error |
| T03 | static scene | baseline low/no events |
| T04 | moving subject | detected |
| T05 | tiny noise | filtered |
| T06 | lighting change | false alarms measured |
| T07 | camera shake | limitation quantified |
| T08 | motion ends | quiet-period boundary correct |
| T09 | saved clip | playable/annotated |
| T10 | disk/writer failure | cleanup/error |
| T11 | cancel | safe partial handling |
| T12 | restart | metadata persists |
| T13 | invalid FPS | safe fallback/error |
| T14 | oversized file | rejected/handled |
| T15 | ROI | outside ignored, if feature exists |

Metrics: precision TP/(TP+FP), recall TP/(TP+FN), F1, false alarms/min, latency, FPS/runtime, clip integrity. Define ground truth and matching tolerance. Record hardware, clip details, settings, results and evidence. Do not invent results.
