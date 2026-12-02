# CCTV Smart Home Security Camera System

A local-first Python prototype for analysing video for motion and reviewing
annotated event clips. See the [documentation index](docs/README.md),
[improvement tickets](docs/improvements/README.md), and [UI roadmap for Phases 1–4](docs/UI_PHASES_1_TO_4.md).

## Features

- Import and validate local MP4, AVI, MOV, MKV or WebM files (up to 2 GB).
- Detect motion with OpenCV MOG2; adjust sensitivity, minimum frame-area
  percentage, persistence, quiet period and pre-roll.
- Define rectangular include/exclude zones and apply cautious shape-based
  human, pet, vehicle or unknown labels. These are heuristics, not identity
  recognition.
- Review, filter, download and delete event clips; inspect event metadata and
  simulated away-mode alerts.
- Optionally monitor a camera attached to the computer running the app. Live
  monitoring starts only after an explicit action; frames are processed locally
  and detected-event clips and metadata are stored locally.
- Store clips and SQLite metadata locally. Optional FFmpeg converts saved
  clips to browser-friendly H.264 when available; the app reports when it
  cannot convert.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements\requirements.txt
python -m streamlit run app.py
```

Open the URL printed by Streamlit, select a supported video and choose
**Start analysis**. FFmpeg is optional but recommended for browser playback of
saved clips. To use the optional local webcam feature, open **Live monitor**,
select the OpenCV camera index and choose **Start monitoring**; navigating away
requests a safe stop. This accesses a camera attached to the machine running
Streamlit, not the browser camera, and does not upload camera footage. Use only
synthetic, licensed or consented footage.

## Tests

```powershell
python -m pytest -q
```

Generated footage, clips, databases, logs and temporary uploads stay under
`data/` and are ignored by Git.

## Scope and evaluation

This prototype detects movement; it does not identify a person or determine
that an intrusion occurred. Lighting changes, camera shake, occlusion,
distance and camera angle can cause missed detections or false alarms.

The official assignment brief and suitable labelled/consented evaluation
footage have not been verified or supplied. Therefore rubric traceability,
precision/recall, usability and performance claims remain outstanding; do not
treat synthetic regression tests as real-world evaluation. The optional webcam
feature has been validated with simulated camera tests only; real-hardware
stability and sustained-run performance remain unverified.
