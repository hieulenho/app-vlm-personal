"""Feature-flagged review API boundary with fail-closed mutation auth."""
from __future__ import annotations

import hmac
import os
from fastapi import APIRouter, Header, HTTPException

from football_tracking.api_contracts import ApiEnvelope, ReviewMutation

router = APIRouter(prefix="/review", tags=["Review"])


def _actor(authorization: str | None) -> str:
    expected = os.environ.get("VLM_REVIEW_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail={"error_code": "STORAGE_UNAVAILABLE", "message": "Review workflow is not configured"})
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail={"error_code": "UNAUTHORIZED", "message": "Authentication required"})
    return "reviewer"


@router.get("/health")
async def review_health() -> dict:
    return ApiEnvelope(status="degraded", data={"enabled": bool(os.environ.get("VLM_REVIEW_TOKEN"))}).__dict__


@router.post("/{review_id}/action")
async def review_action(review_id: str, mutation: dict, authorization: str | None = Header(default=None)) -> dict:
    actor = _actor(authorization)
    try:
        request = ReviewMutation(
            review_id=review_id,
            action=str(mutation.get("action", "")),
            actor=actor,
            reason=str(mutation.get("reason", "")),
            expected_revision=int(mutation.get("expected_revision", 0)),
            evidence_refs=tuple(mutation.get("evidence_refs") or ()),
            label=dict(mutation.get("label") or {}),
            idempotency_key=str(mutation.get("idempotency_key", "")),
            request_id=str(mutation.get("request_id", "")),
            correlation_id=str(mutation.get("correlation_id", "")),
        )
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail={"error_code": "VALIDATION_ERROR", "message": str(exc)[:160]}) from exc
    # Persistence wiring stays opt-in; never claim a mutation succeeded without a store.
    raise HTTPException(status_code=503, detail={"error_code": "STORAGE_UNAVAILABLE", "message": "Review persistence is not configured"})
