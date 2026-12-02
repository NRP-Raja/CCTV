# System Architecture

Single-machine modular design. UI separate from processing; SQLite metadata; local clip files.

Components: UI/source/settings/progress/review; input validator; video pipeline/frame timestamps; detector/motion masks; annotation; event manager; clip recorder; metadata persistence; local storage/retention manager.

Flow: local video or explicitly started local camera → validation/capture and frame loop → detector → event state → annotation → recorder → metadata → review UI. Local-only processing. Decoder/camera/writer/DB failures handled and resources released; failed clips never marked saved.

Architecture source: User → Streamlit UI → Validator → Video Pipeline → Motion Detector → Event Manager → Recorder → Local Clips; Event Manager → SQLite; UI reads DB/clips. Principles: separation, testable seams, explicit states, privacy, requirement traceability. Resolve codec and background processing via spike.
