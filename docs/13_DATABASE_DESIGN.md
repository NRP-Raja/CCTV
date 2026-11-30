# Database Design

SQLite metadata only; clips remain files.

Proposed events: id UUID primary key; source_label; started_at/end_at (source time semantics); created_at UTC; duration; detection_count; clip_path relative; status (recording/saved/failed/cancelled); settings_json/version; error_message.

app_settings: key primary key; value_json validated; updated_at UTC. Add detections table only if individual detection records needed.

Integrity: known statuses, non-negative values, generated IDs, safe relative paths, schema version, parameterised SQL and transaction on finalisation. Deletion coordinates DB/file; report failures; orphan cleanup separate. Never store video BLOBs.
