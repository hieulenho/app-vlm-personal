"""Candidate linking policy; confirmation is always explicit."""
from __future__ import annotations

from dataclasses import replace
from .contracts import CandidateLink, LinkStatus


class CandidateLinkService:
    def __init__(self, minimum_score: float = 0.65, ambiguity_margin: float = 0.05) -> None:
        if not 0 <= minimum_score <= 1 or not 0 <= ambiguity_margin <= 1:
            raise ValueError("link thresholds must be in [0,1]")
        self.minimum_score = minimum_score
        self.ambiguity_margin = ambiguity_margin
        self._links: dict[str, CandidateLink] = {}

    def propose(self, session_id: str, canonical_track_id: str, target_id: str, score: float, *, evidence_refs: tuple[str, ...] = (), runner_up_score: float = 0.0) -> CandidateLink | None:
        if score < self.minimum_score or score - runner_up_score < self.ambiguity_margin:
            return None
        link_id = f"{session_id}:{canonical_track_id}:{target_id}"
        link = CandidateLink(link_id, session_id, canonical_track_id, target_id, score, evidence_refs=evidence_refs, reason_codes=("similarity_candidate", "explicit_review_required"))
        self._links[link_id] = link
        return link

    def confirm(self, link_id: str, *, actor: str, reason: str, evidence_refs: tuple[str, ...]) -> CandidateLink:
        link = self._links[link_id]
        if not actor or not reason or not evidence_refs:
            raise ValueError("link confirmation requires actor, reason, and evidence")
        updated = replace(link, status=LinkStatus.VERIFIED, reviewed_by=actor, reviewed_at=link.proposed_at, evidence_refs=evidence_refs)
        self._links[link_id] = updated
        return updated

    def reject(self, link_id: str, *, actor: str, reason: str) -> CandidateLink:
        if not actor or not reason:
            raise ValueError("link rejection requires actor and reason")
        updated = replace(self._links[link_id], status=LinkStatus.REJECTED, reviewed_by=actor, reviewed_at=link.proposed_at)
        self._links[link_id] = updated
        return updated

    def get(self, link_id: str) -> CandidateLink | None:
        return self._links.get(link_id)
