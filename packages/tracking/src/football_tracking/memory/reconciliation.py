"""Deterministic, dry-run-first projection reconciliation."""
from __future__ import annotations

from dataclasses import dataclass

from .audit import AuditLog
from .contracts import VerificationStatus
from .storage import RelationalMemoryStore, VectorMemoryStore


@dataclass(frozen=True)
class ReconciliationReport:
    stale_vectors: tuple[str, ...] = ()
    missing_objects: tuple[str, ...] = ()
    repaired: tuple[str, ...] = ()
    dry_run: bool = True


class Reconciler:
    def __init__(self, relational: RelationalMemoryStore, vectors: VectorMemoryStore, audit: AuditLog | None = None) -> None:
        self.relational = relational
        self.vectors = vectors
        self.audit = audit

    def reconcile(self, vector_ids: tuple[str, ...], *, dry_run: bool = True) -> ReconciliationReport:
        stale = []
        missing = []
        repaired = []
        for object_id in sorted(vector_ids):
            record = self.relational.get_object(object_id)
            if record is None:
                missing.append(object_id)
                if not dry_run:
                    self.vectors.delete(object_id)
                    repaired.append(object_id)
            elif record.verification_status is not VerificationStatus.VERIFIED or record.deleted_at or record.invalidated_at:
                stale.append(object_id)
                if not dry_run:
                    self.vectors.delete(object_id)
                    repaired.append(object_id)
        if self.audit is not None:
            self.audit.append(action="reconcile", entity_type="projection", entity_id="vector", actor="system", reason="deterministic reconciliation", metadata={"dry_run": dry_run, "stale": stale, "missing": missing, "repaired": repaired})
        return ReconciliationReport(tuple(stale), tuple(missing), tuple(sorted(repaired)), dry_run)
