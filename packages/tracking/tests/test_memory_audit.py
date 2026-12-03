from __future__ import annotations

import unittest

from football_tracking.memory.audit import AuditLog
from football_tracking.memory.reconciliation import Reconciler
from football_tracking.memory.storage import InMemoryMemoryStore, InMemoryVectorStore
from football_tracking.memory.contracts import PersistentObject, VerificationStatus


class MemoryAuditTests(unittest.TestCase):
    def test_audit_redacts_secrets_and_verifies_chain(self):
        log = AuditLog()
        event = log.append(action="verify", entity_type="object", entity_id="o1", actor="reviewer", reason="review", metadata={"api_key": "secret", "safe": "yes"})
        self.assertEqual("[REDACTED]", event.metadata["api_key"])
        self.assertTrue(log.verify_chain())

    def test_reconciliation_dry_run_then_repairs_stale_vector(self):
        relational = InMemoryMemoryStore()
        vectors = InMemoryVectorStore()
        relational.put_object(PersistentObject("o1", verification_status=VerificationStatus.UNVERIFIED))
        vectors.upsert("o1", (1.0, 0.0), verified=True)
        report = Reconciler(relational, vectors).reconcile(("o1", "missing"), dry_run=True)
        self.assertEqual(("o1",), report.stale_vectors)
        self.assertEqual(("missing",), report.missing_objects)
        repaired = Reconciler(relational, vectors).reconcile(("o1", "missing"), dry_run=False)
        self.assertEqual(("missing", "o1"), repaired.repaired)
        self.assertEqual([], vectors.search((1.0, 0.0), top_k=5))


if __name__ == "__main__":
    unittest.main()
