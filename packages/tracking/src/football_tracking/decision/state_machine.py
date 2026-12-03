"""Explicit decision status transition validation."""
from __future__ import annotations

from football_tracking.contracts import EventStatus


_ALLOWED: dict[EventStatus, frozenset[EventStatus]] = {
    EventStatus.PENDING: frozenset({EventStatus.PENDING, EventStatus.CANDIDATE, EventStatus.UNKNOWN, EventStatus.REJECTED, EventStatus.STALE}),
    EventStatus.CANDIDATE: frozenset({EventStatus.CANDIDATE, EventStatus.PENDING, EventStatus.UNKNOWN, EventStatus.REJECTED, EventStatus.STALE, EventStatus.VERIFIED}),
    EventStatus.UNKNOWN: frozenset({EventStatus.UNKNOWN, EventStatus.CANDIDATE, EventStatus.PENDING, EventStatus.STALE}),
    EventStatus.REJECTED: frozenset({EventStatus.REJECTED, EventStatus.STALE}),
    EventStatus.VERIFIED: frozenset({EventStatus.VERIFIED, EventStatus.STALE}),
    EventStatus.STALE: frozenset({EventStatus.STALE}),
}


def transition_allowed(current: EventStatus, target: EventStatus, *, explicit_review: bool = False) -> bool:
    if target is EventStatus.VERIFIED and not explicit_review:
        return False
    return target in _ALLOWED[current]


def validate_transition(current: EventStatus, target: EventStatus, *, explicit_review: bool = False) -> None:
    if not transition_allowed(current, target, explicit_review=explicit_review):
        raise ValueError(f"invalid decision transition: {current.value} -> {target.value}")
