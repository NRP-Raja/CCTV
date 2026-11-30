# CCTV Smart Home Security Camera System

Python-based prototype for the CSY3058 Media Technology assessment. Documentation-first; see [docs index](docs/README.md).

## Implementation

The prototype provides local video import, frame processing, MOG2 motion
detection, timestamp and bounding-box annotation, event MP4 clips, SQLite
event metadata, and a Streamlit dashboard.

### Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements\requirements.txt
python -m streamlit run app.py
```

Open the URL printed by Streamlit, select a supported video, tune detection
settings, and choose **Start analysis**. Only synthetic, licensed or
consented footage should be used.

### Tests

```powershell
python -m pytest -q
```

Generated footage, clips, databases and temporary uploads are ignored by Git
and remain under `data/`.

**Core scope:** import video, detect motion, save annotated event clips. Proposed stack: Python, OpenCV, Streamlit, SQLite metadata and local clip files. File input and classical motion detection first; webcam/person detection are stretch features.

**Assignment details recorded during planning:** deadline 24 January 2027, 17:00 UK; working rubric implementation 40%, research 20%, design 20%, evaluation 10%, report 10%. Verify against the official NILE brief. Never commit CCTV footage, generated clips, DB files or secrets.

Current state: documentation scaffold committed. Brief verification and requirement sign-off are the next tasks
