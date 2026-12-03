"""Verified-only retrieval and bounded RAG context construction."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import re
from typing import Iterable

from .config import RAGPolicy
from .contracts import (
    PersistentObject,
    Provenance,
    RAGContext,
    RetrievalRecord,
    VerificationStatus,
)
from .storage import RelationalMemoryStore, VectorMemoryStore


class VerifiedOnlyRetriever:
    def __init__(self, relational: RelationalMemoryStore, vectors: VectorMemoryStore) -> None:
        self.relational = relational
        self.vectors = vectors

    def retrieve(
        self,
        vector: tuple[float, ...],
        *,
        top_k: int = 5,
        taxonomy_version: str | None = None,
    ) -> tuple[RetrievalRecord, ...]:
        records: list[RetrievalRecord] = []
        for rank, (object_id, score) in enumerate(self.vectors.search(vector, top_k=max(0, top_k) * 2), 1):
            obj = self.relational.get_object(object_id)
            if obj is None or obj.verification_status is not VerificationStatus.VERIFIED:
                continue
            if obj.deleted_at or obj.invalidated_at:
                continue
            if taxonomy_version and obj.taxonomy_version != taxonomy_version:
                continue
            provenance = Provenance(
                session_id="memory",
                canonical_track_id=f"memory:{object_id}",
                taxonomy_version=obj.taxonomy_version,
                evidence_refs=obj.evidence_refs,
                source_service="verified-retriever",
            )
            records.append(RetrievalRecord(
                rank=len(records) + 1,
                persistent_object_id=obj.persistent_object_id,
                similarity_score=score,
                verification_status=obj.verification_status,
                class_label=obj.class_label,
                fine_label=obj.fine_label,
                attributes=dict(obj.attributes),
                evidence_refs=obj.evidence_refs,
                provenance=provenance,
            ))
            if len(records) >= top_k:
                break
        return tuple(records)


class RAGContextBuilder:
    def __init__(self, policy: RAGPolicy | None = None) -> None:
        self.policy = policy or RAGPolicy()

    @staticmethod
    def _safe(value: object, limit: int) -> str:
        text = re.sub(r"[\x00-\x1f\x7f]", " ", str(value)).replace("\n", " ")
        return " ".join(text.split())[:limit]

    def build(
        self,
        records: Iterable[RetrievalRecord],
        *,
        request_id: str,
        session_id: str,
        canonical_track_id: str,
        degraded: bool = False,
    ) -> RAGContext:
        ordered = sorted(records, key=lambda item: (-round(item.similarity_score, 8), item.persistent_object_id))
        selected: list[RetrievalRecord] = []
        lines = ["REFERENCE ONLY: VERIFIED HISTORICAL SIMILARITY HINTS, NOT GROUND TRUTH"]
        for record in ordered:
            if record.similarity_score < self.policy.min_similarity_score or len(selected) >= self.policy.max_items:
                continue
            attrs = {
                key: self._safe(record.attributes[key], self.policy.max_value_chars)
                for key in sorted(record.attributes)[: self.policy.max_attributes]
            }
            line = json.dumps({
                "persistent_object_id": record.persistent_object_id,
                "class_label": self._safe(record.class_label, self.policy.max_value_chars),
                "fine_label": self._safe(record.fine_label, self.policy.max_value_chars),
                "similarity_score": round(record.similarity_score, 6),
                "attributes": attrs,
                "evidence_refs": list(record.evidence_refs[:2]),
                "disclaimer": record.disclaimer,
            }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            candidate = "\n".join(lines + [line])
            if len(candidate) > self.policy.max_chars:
                break
            lines.append(line)
            selected.append(replace(record, rank=len(selected) + 1))
        rendered = "\n".join(lines) if selected else ""
        digest = hashlib.sha256(rendered.encode("utf-8")).hexdigest() if rendered else ""
        return RAGContext(
            request_id=request_id,
            session_id=session_id,
            canonical_track_id=canonical_track_id,
            records=tuple(selected),
            rendered_context=rendered,
            truncated_count=max(0, len(ordered) - len(selected)),
            max_chars=self.policy.max_chars,
            context_digest=digest,
            degraded=degraded,
        )
