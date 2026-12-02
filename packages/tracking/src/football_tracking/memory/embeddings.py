"""Provider-neutral deterministic embeddings for tests and fixtures."""
from __future__ import annotations

import hashlib
import math


class HashEmbeddingProvider:
    """Generate stable normalized vectors without loading model weights."""

    def __init__(self, dimension: int = 16) -> None:
        if dimension < 2:
            raise ValueError("dimension must be at least two")
        self.dimension = dimension
        self.backend_name = "hash-fixture"
        self.model_id = f"hash-fixture-{dimension}"

    def embed(self, content: bytes) -> tuple[float, ...]:
        values = []
        digest = hashlib.sha256(content).digest()
        for index in range(self.dimension):
            values.append((digest[index % len(digest)] / 255.0) * 2.0 - 1.0)
        norm = math.sqrt(sum(value * value for value in values))
        return tuple(value / norm for value in values)
