# Testing and Evaluation

Run the automated regression suite with `python -m pytest -q`. It covers
synthetic video validation and processing, sensitivity ordering, zones,
pre-roll, per-event counts, clip annotations/playability, schema migration,
cancellation, and Streamlit page loading. These deterministic synthetic
tests verify software behavior, not real-world detection quality.

Manual checks should include upload and preview, settings, progress and
cancellation, event filtering/playback/download/deletion, and browser playback
with and without FFmpeg. Test static scenes, movement, small noise, lighting
changes, camera shake, invalid FPS, malformed input, writer failures and
restart persistence.

For a real evaluation, use labelled, consented footage; define event matching
tolerance and ground truth; record hardware, clips and settings; and report
precision, recall, F1, false alarms per minute, latency, throughput and clip
integrity. The labelled data and official assignment brief are not available
for this implementation, so these metrics and rubric traceability remain
unverified. Do not invent results.
