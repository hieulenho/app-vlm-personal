# Review Workflow

Review is an explicit authenticated/admin workflow separate from the legacy `DoiTuong` manual catalog. Reviewers inspect evidence, semantic/provider provenance, decision trace, and advisory retrieval. Verify/correct/reject/unknown/invalidate/link actions require actor, reason, evidence where applicable, current revision, idempotency, and an audit event.

Provider acceptance, similarity, or manual catalog save never self-promotes memory. Candidate and unknown are valid states; invalidated/deleted records are excluded from production retrieval. If persistence/auth is unavailable, the review API fails closed or reports degraded and never fabricates success.
