from __future__ import annotations

import hashlib
import sqlite3
import unittest

from football_tracking.memory import (
    AsyncMemoryWriteQueue,
    InMemoryMemoryStore,
    InMemoryVectorStore,
    ObjectObservation,
    PersistentObject,
    Provenance,
    RAGContextBuilder,
    RAGPolicy,
    VerificationStatus,
    VerifiedOnlyRetriever,
)
from football_tracking.memory.blob_store import LocalEvidenceStore, PrivateEvidenceStore
from football_tracking.memory.contracts import RetrievalRecord
from football_tracking.memory.embeddings import HashEmbeddingProvider
from football_tracking.memory.linking import CandidateLinkService
from football_tracking.memory.qdrant_store import QdrantConfigurationError, QdrantVectorStore
from football_tracking.memory.service import ObjectMemoryService
from football_tracking.memory.sqlite_store import SQLiteMemoryStore


class MemoryPhase6Tests(unittest.TestCase):
    def _object(self, object_id: str = "object-1", status: VerificationStatus = VerificationStatus.UNVERIFIED) -> PersistentObject:
        kwargs = {}
        if status is VerificationStatus.VERIFIED:
            kwargs = {"evidence_refs": ("e1",), "verified_by": "reviewer", "verified_at": "2026-01-01T00:00:00+00:00"}
        return PersistentObject(persistent_object_id=object_id, verification_status=status, **kwargs)

    def test_explicit_verification_and_invalidation_remove_vector(self):
        relational = InMemoryMemoryStore()
        vectors = InMemoryVectorStore()
        relational.put_object(self._object())
        service = ObjectMemoryService(relational, vectors)
        service.verify("object-1", actor="reviewer", reason="confirmed evidence", evidence_refs=("e1",))
        vectors.upsert("object-1", (1.0, 0.0), verified=True)
        self.assertEqual(("object-1",), (VerifiedOnlyRetriever(relational, vectors).retrieve((1.0, 0.0), top_k=1)[0].persistent_object_id,))
        service.invalidate("object-1", actor="reviewer", reason="new contrary evidence")
        self.assertEqual((), VerifiedOnlyRetriever(relational, vectors).retrieve((1.0, 0.0), top_k=1))

    def test_candidate_observation_cannot_be_verified(self):
        observation = ObjectObservation("obs-1", Provenance("s1", "s1:t1"))
        with self.assertRaises(ValueError):
            ObjectObservation("obs-2", observation.provenance, verification_status=VerificationStatus.VERIFIED)

    def test_sqlite_migration_and_round_trip(self):
        store = SQLiteMemoryStore(":memory:")
        store.put_object(self._object("sql-1"))
        store.put_observation(ObjectObservation("obs-1", Provenance("s1", "s1:t1")))
        self.assertEqual("sql-1", store.get_object("sql-1").persistent_object_id)
        self.assertEqual("s1", store.observations()[0].provenance.session_id)
        store.close()

    def test_rag_is_bounded_and_deterministic(self):
        obj = self._object("object-1", VerificationStatus.VERIFIED)
        record = RetrievalRecord(1, obj.persistent_object_id, 0.9, VerificationStatus.VERIFIED, "vehicle", "car", {"z": "x\nunsafe", "a": "y"}, ("e1",), Provenance("memory", "memory:object-1"))
        builder = RAGContextBuilder(RAGPolicy(max_items=1, max_chars=600))
        first = builder.build([record], request_id="r", session_id="s", canonical_track_id="s:t1")
        second = builder.build([record], request_id="r", session_id="s", canonical_track_id="s:t1")
        self.assertEqual(first.context_digest, second.context_digest)
        self.assertLessEqual(len(first.rendered_context), 600)
        self.assertIn("NOT GROUND TRUTH", first.rendered_context)

    def test_linking_requires_margin_and_review(self):
        links = CandidateLinkService(minimum_score=0.7, ambiguity_margin=0.1)
        self.assertIsNone(links.propose("s", "s:t1", "object-1", 0.8, runner_up_score=0.75))
        link = links.propose("s", "s:t1", "object-1", 0.8, runner_up_score=0.5)
        self.assertIsNotNone(link)
        with self.assertRaises(ValueError):
            links.confirm(link.link_id, actor="reviewer", reason="ok", evidence_refs=())

    def test_queue_rejects_verified_and_bounds(self):
        writes = []
        queue = AsyncMemoryWriteQueue(writes.append, maxsize=1)
        self.assertFalse(queue.enqueue(object(), idempotency_key="verified", verification_status="verified").accepted)
        self.assertTrue(queue.enqueue(object(), idempotency_key="one").accepted)
        queue.flush()
        queue.close()
        self.assertEqual(1, len(writes))

    def test_embedding_and_private_storage(self):
        provider = HashEmbeddingProvider(8)
        self.assertEqual(provider.embed(b"same"), provider.embed(b"same"))
        self.assertAlmostEqual(sum(x * x for x in provider.embed(b"same")), 1.0, places=5)
        with self.assertRaises(ValueError):
            PrivateEvidenceStore(allow_public_bucket=True)
        with self.assertRaises(ValueError):
            QdrantVectorStore("http://remote.example")
        local = LocalEvidenceStore("memory-test-evidence")
        try:
            local.put("e1", b"data", "image/jpeg")
            self.assertTrue(local.delete("e1"))
        finally:
            import shutil
            shutil.rmtree("memory-test-evidence", ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
