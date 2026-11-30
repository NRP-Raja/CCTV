# Event Recording and Storage

Event boundaries are detector-defined approximations. Start on confirmed motion; write annotated frames; continue through configurable quiet period; finalise and validate clip; persist metadata. Pre-event buffer is optional stretch.

Generated safe names (timestamp + UUID); never use uploaded filename directly. Metadata: ID, source label, source start/end, UTC created, duration, detection count, settings/version, relative clip path, status and sanitised error.

Video files on disk, metadata in SQLite. Local storage; retention/deletion only if implemented. Release writer on every path; handle disk full; avoid overwrites; partial clips handled. States: detected/recording/finalising/saved or failed/cancelled.
