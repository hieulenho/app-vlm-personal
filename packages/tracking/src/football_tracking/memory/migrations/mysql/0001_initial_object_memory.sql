CREATE TABLE IF NOT EXISTS memory_schema_migrations (
    version VARCHAR(128) PRIMARY KEY,
    checksum CHAR(64) NOT NULL,
    applied_at VARCHAR(64) NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_objects (
    persistent_object_id VARCHAR(191) PRIMARY KEY,
    payload_json JSON NOT NULL,
    verification_status VARCHAR(32) NOT NULL,
    taxonomy_version VARCHAR(128) NOT NULL,
    deleted_at VARCHAR(64) NULL,
    invalidated_at VARCHAR(64) NULL,
    revision INT NOT NULL
);
CREATE TABLE IF NOT EXISTS memory_observations (
    observation_id VARCHAR(191) PRIMARY KEY,
    session_id VARCHAR(191) NOT NULL,
    canonical_track_id VARCHAR(191) NOT NULL,
    persistent_object_id VARCHAR(191) NULL,
    payload_json JSON NOT NULL,
    processing_status VARCHAR(32) NOT NULL,
    verification_status VARCHAR(32) NOT NULL,
    CONSTRAINT fk_memory_observation_object FOREIGN KEY (persistent_object_id)
        REFERENCES memory_objects (persistent_object_id)
);
CREATE INDEX ix_memory_objects_status ON memory_objects (verification_status, taxonomy_version);
CREATE INDEX ix_memory_observations_session ON memory_observations (session_id, canonical_track_id);
