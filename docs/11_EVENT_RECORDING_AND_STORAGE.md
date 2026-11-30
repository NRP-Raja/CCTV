# Event Recording and Storage

Event boundaries are detector-defined approximations. Recording begins after
motion confirmation and can include a bounded pre-roll; it ends after the
configured quiet period. The writer is released and the clip is reopened for
validation before metadata is finalised. Cancellation may preserve a valid
partial clip.

Generated clip names use a timestamp and random identifier; uploaded names
are not used as paths. Clips are stored as files and event metadata in SQLite.
Saved clips are re-encoded to H.264 with FFmpeg when available; conversion
failure keeps the original clip and stores a warning. A JSON sidecar records
event metadata, source-time range, settings and the resulting codec.

Metadata includes event ID, source label, source start/end, UTC creation time,
duration, per-event motion-frame count, category, zone, pre-roll, source
duration, settings/version, relative clip path, status, warning and error.
Only relative clip paths within the local data directory are accepted.
Deleting an event removes its clip and sidecar along with its database entry.
