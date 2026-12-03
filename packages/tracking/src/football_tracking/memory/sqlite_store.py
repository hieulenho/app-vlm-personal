"""SQLite relational memory store for local and CI use."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Sequence

from .contracts import ObjectObservation, PersistentObject, Provenance, ProcessingStatus, VerificationStatus
from .migrator import MigrationRunner
from .storage import BackendHealth


class SQLiteMemoryStore:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.connection = sqlite3.connect(str(path), check_same_thread=False)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        MigrationRunner(self.connection).run()

    def put_object(self, record: PersistentObject) -> None:
        payload = json.dumps({
            "persistent_object_id": record.persistent_object_id,
            "class_label": record.class_label,
            "fine_label": record.fine_label,
            "attributes": record.attributes,
            "verification_status": record.verification_status.value,
            "taxonomy_version": record.taxonomy_version,
            "evidence_refs": list(record.evidence_refs),
            "verified_by": record.verified_by,
            "verified_at": record.verified_at,
            "invalidated_at": record.invalidated_at,
            "deleted_at": record.deleted_at,
            "retention_until": record.retention_until,
            "revision": record.revision,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "schema_version": record.schema_version,
        }, sort_keys=True)
        self.connection.execute(
            "INSERT OR REPLACE INTO memory_objects VALUES (?, ?, ?, ?, ?, ?, ?)",
            (record.persistent_object_id, payload, record.verification_status.value, record.taxonomy_version, record.deleted_at, record.invalidated_at, record.revision),
        )
        self.connection.commit()

    def get_object(self, persistent_object_id: str) -> PersistentObject | None:
        row = self.connection.execute("SELECT payload_json FROM memory_objects WHERE persistent_object_id = ?", (persistent_object_id,)).fetchone()
        if row is None:
            return None
        data = json.loads(row[0])
        data["verification_status"] = VerificationStatus(data["verification_status"])
        data["attributes"] = dict(data.get("attributes") or {})
        data["evidence_refs"] = tuple(data.get("evidence_refs") or ())
        return PersistentObject(**data)

    def put_observation(self, record: ObjectObservation) -> None:
        payload = json.dumps({
            "observation_id": record.observation_id,
            "provenance": {**record.provenance.__dict__, "evidence_refs": list(record.provenance.evidence_refs)},
            "processing_status": record.processing_status.value,
            "verification_status": record.verification_status.value,
            "persistent_object_id": record.persistent_object_id,
            "class_label": record.class_label,
            "fine_label": record.fine_label,
            "confidence": record.confidence,
            "uncertainty": record.uncertainty,
            "label_revision": record.label_revision,
            "embedding_ref": record.embedding_ref,
            "created_at": record.created_at,
            "schema_version": record.schema_version,
        }, sort_keys=True)
        self.connection.execute(
            "INSERT OR REPLACE INTO memory_observations VALUES (?, ?, ?, ?, ?, ?, ?)",
            (record.observation_id, record.provenance.session_id, record.provenance.canonical_track_id, record.persistent_object_id, payload, record.processing_status.value, record.verification_status.value),
        )
        self.connection.commit()

    def observations(self, session_id: str | None = None) -> Sequence[ObjectObservation]:
        query = "SELECT payload_json FROM memory_observations"
        args: tuple[str, ...] = ()
        if session_id is not None:
            query += " WHERE session_id = ?"
            args = (session_id,)
        result = []
        for (payload,) in self.connection.execute(query, args):
            data = json.loads(payload)
            data["processing_status"] = ProcessingStatus(data["processing_status"])
            data["verification_status"] = VerificationStatus(data["verification_status"])
            data["persistent_object_id"] = data.get("persistent_object_id")
            provenance = data["provenance"]
            provenance["evidence_refs"] = tuple(provenance.get("evidence_refs") or ())
            data["provenance"] = Provenance(**provenance)
            result.append(ObjectObservation(**data))
        return tuple(result)

    def update_object(self, record: PersistentObject) -> None:
        if self.get_object(record.persistent_object_id) is None:
            raise KeyError(record.persistent_object_id)
        self.put_object(record)

    def health(self) -> BackendHealth:
        return BackendHealth("sqlite", True)

    def close(self) -> None:
        self.connection.close()
