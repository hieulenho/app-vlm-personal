CREATE TABLE IF NOT EXISTS memory_schema_migrations (
    version TEXT PRIMARY KEY,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_objects (
    persistent_object_id TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    taxonomy_version TEXT NOT NULL,
    deleted_at TEXT,
    invalidated_at TEXT,
    revision INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_observations (
    observation_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    canonical_track_id TEXT NOT NULL,
    persistent_object_id TEXT,
    payload_json TEXT NOT NULL,
    processing_status TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    FOREIGN KEY (persistent_object_id) REFERENCES memory_objects(persistent_object_id)
);
CREATE INDEX IF NOT EXISTS ix_memory_objects_status ON memory_objects (verification_status, taxonomy_version);
CREATE INDEX IF NOT EXISTS ix_memory_observations_session ON memory_observations (session_id, canonical_track_id);
