"""Append-only, hash-chained memory audit events."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import re
from typing import Any


_SECRET_KEYS = re.compile(r"token|secret|password|api[_-]?key|authorization|image_b64", re.I)


@dataclass(frozen=True)
class AuditEvent:
    action: str
    entity_type: str
    entity_id: str
    actor: str
    reason: str
    metadata: dict[str, Any]
    event_time: str
    previous_hash: str = ""
    event_hash: str = ""


class AuditLog:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    @staticmethod
    def _scrub(value: Any) -> Any:
        if isinstance(value, dict):
            return {key: "[REDACTED]" if _SECRET_KEYS.search(key) else AuditLog._scrub(item) for key, item in value.items()}
        if isinstance(value, list):
            return [AuditLog._scrub(item) for item in value]
        return value

    def append(self, *, action: str, entity_type: str, entity_id: str, actor: str, reason: str, metadata: dict[str, Any] | None = None) -> AuditEvent:
        previous = self.events[-1].event_hash if self.events else ""
        event_time = datetime.now(UTC).isoformat()
        payload = {"action": action, "entity_type": entity_type, "entity_id": entity_id, "actor": actor, "reason": reason, "metadata": self._scrub(metadata or {}), "event_time": event_time, "previous_hash": previous}
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
        event = AuditEvent(**payload, event_hash=digest)
        self.events.append(event)
        return event

    def verify_chain(self) -> bool:
        previous = ""
        for event in self.events:
            payload = {"action": event.action, "entity_type": event.entity_type, "entity_id": event.entity_id, "actor": event.actor, "reason": event.reason, "metadata": event.metadata, "event_time": event.event_time, "previous_hash": previous}
            expected = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
            if event.previous_hash != previous or event.event_hash != expected:
                return False
            previous = event.event_hash
        return True
