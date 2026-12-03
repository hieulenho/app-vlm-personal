"""Evidence blob boundaries with private-by-default security checks."""
from __future__ import annotations

import hashlib
from pathlib import Path

from .storage import BackendHealth, InMemoryEvidenceStore


class PrivateEvidenceStore(InMemoryEvidenceStore):
    """CI-safe evidence store; remote adapters must satisfy the same policy."""

    def __init__(self, *, allow_public_bucket: bool = False, max_bytes: int = 2_000_000) -> None:
        if allow_public_bucket:
            raise ValueError("public evidence buckets are forbidden")
        super().__init__()
        self.max_bytes = max_bytes

    def put(self, evidence_id: str, content: bytes, content_type: str) -> str:
        if len(content) > self.max_bytes:
            raise ValueError("evidence exceeds configured limit")
        if not content_type or "/" not in content_type:
            raise ValueError("content_type must be a MIME type")
        return super().put(evidence_id, content, content_type)

    @staticmethod
    def content_hash(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()


class LocalEvidenceStore(PrivateEvidenceStore):
    """Optional local store with path confinement; never exposes a public URL."""

    def __init__(self, root: str | Path, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, evidence_id: str, content: bytes, content_type: str) -> str:
        if "/" in evidence_id or "\\" in evidence_id or evidence_id in {".", ".."}:
            raise ValueError("unsafe evidence key")
        super().put(evidence_id, content, content_type)
        path = (self.root / evidence_id).resolve()
        if self.root not in path.parents:
            raise ValueError("evidence path escapes configured root")
        path.write_bytes(content)
        return str(path)

    def delete(self, evidence_id: str) -> bool:
        path = (self.root / evidence_id).resolve()
        if self.root not in path.parents:
            raise ValueError("unsafe evidence key")
        path.unlink(missing_ok=True)
        return super().delete(evidence_id)
