# Database Design

SQLite stores metadata and settings; video clips remain files. The current
event schema is version 3 and includes event ID, source label, source-time
start/end, UTC creation time, clip/source durations, per-event motion-frame
count, relative clip path, category, zone, pre-roll duration, settings JSON
and version, status, conversion warning and error message.

`app_settings` stores validated JSON values and update times. `alerts` stores
simulated away-mode alert/light events linked to event IDs. Clips are not
stored as database BLOBs.

Startup migrates legacy timestamp fields and adds missing columns. Interrupted
`recording` rows are marked failed. Writes use parameterised SQL; finalisation
validates event status and confines clip paths to the local data directory.
Event deletion removes associated alert rows through the foreign-key cascade;
the UI also removes the clip and JSON sidecar.
