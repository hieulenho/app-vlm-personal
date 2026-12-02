"""Explicit lifecycle operations for object memory."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from .contracts import PersistentObject, VerificationEvent, VerificationStatus, transition_allowed
from .storage import RelationalMemoryStore, VectorMemoryStore


class ObjectMemoryService:
    def __init__(self, relational: RelationalMemoryStore, vectors: VectorMemoryStore | None = None) -> None:
        self.relational = relational
        self.vectors = vectors

    def verify(self, persistent_object_id: str, *, actor: str, reason: str, evidence_refs: tuple[str, ...]) -> VerificationEvent:
        current = self.relational.get_object(persistent_object_id)
        if current is None:
            raise KeyError(persistent_object_id)
        if not actor or not reason or not evidence_refs:
            raise ValueError("verification requires actor, reason, and evidence")
        target = VerificationStatus.VERIFIED
        if not transition_allowed(current.verification_status, target):
            raise ValueError(f"invalid verification transition: {current.verification_status.value} -> verified")
        now = datetime.now(UTC).isoformat()
        updated = replace(current, verification_status=target, evidence_refs=tuple(evidence_refs), verified_by=actor, verified_at=now, updated_at=now, revision=current.revision + 1)
        self.relational.update_object(updated)
        return VerificationEvent(f"verify:{persistent_object_id}:{updated.revision}", persistent_object_id, current.verification_status, target, actor, reason, tuple(evidence_refs), now)

    def invalidate(self, persistent_object_id: str, *, actor: str, reason: str) -> VerificationEvent:
        current = self.relational.get_object(persistent_object_id)
        if current is None:
            raise KeyError(persistent_object_id)
        if not actor or not reason or not transition_allowed(current.verification_status, VerificationStatus.INVALIDATED):
            raise ValueError("invalid invalidation request")
        now = datetime.now(UTC).isoformat()
        updated = replace(current, verification_status=VerificationStatus.INVALIDATED, invalidated_at=now, updated_at=now, revision=current.revision + 1)
        self.relational.update_object(updated)
        if self.vectors is not None:
            self.vectors.delete(persistent_object_id)
        return VerificationEvent(f"invalidate:{persistent_object_id}:{updated.revision}", persistent_object_id, current.verification_status, VerificationStatus.INVALIDATED, actor, reason, current.evidence_refs, now)

    def delete(self, persistent_object_id: str, *, actor: str, reason: str) -> VerificationEvent:
        current = self.relational.get_object(persistent_object_id)
        if current is None:
            raise KeyError(persistent_object_id)
        if not actor or not reason:
            raise ValueError("deletion requires actor and reason")
        now = datetime.now(UTC).isoformat()
        updated = replace(current, deleted_at=now, updated_at=now, revision=current.revision + 1)
        self.relational.update_object(updated)
        if self.vectors is not None:
            self.vectors.delete(persistent_object_id)
        return VerificationEvent(f"delete:{persistent_object_id}:{updated.revision}", persistent_object_id, current.verification_status, current.verification_status, actor, reason, current.evidence_refs, now)
