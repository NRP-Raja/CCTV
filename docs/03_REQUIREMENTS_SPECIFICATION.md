# Requirements Specification

P0=assignment core, P1=quality MVP, P2=stretch; validate BR requirements against brief.

| ID | Priority | Acceptance |
|---|---|---|
| FR01 | P0 | Select supported video; invalid input gives clear error |
| FR02 | P0 | Decode frames and show processing state |
| FR03 | P0 | Detect motion |
| FR04 | P0 | Annotate motion and timestamp |
| FR05 | P0 | Save playable annotated event clip with documented boundaries |
| FR06 | P1 | Configure sensitivity and minimum area |
| FR07 | P1 | Event list with time/status/clip |
| FR08 | P1 | Playback saved clip |
| FR09 | P1 | Cancel safely; handle partial output |
| FR10 | P1 | Empty/progress/success/error UI states |
| FR11 | P1 | Metadata persists across restart |
| FR12 | P2 | Webcam input |
| FR13 | P2 | ROI zones |
| FR14 | P2 | Person detection, model/limitations documented |
| FR15 | P2 | CSV summary export |

NFRs: usability, robustness/resource cleanup, measured performance, local privacy, safe file paths, maintainability, reproducibility, accessible labels, documented platform. User stories: import, see motion, review clips, tune detector, reproduce tests. Map each requirement to test/evidence.
