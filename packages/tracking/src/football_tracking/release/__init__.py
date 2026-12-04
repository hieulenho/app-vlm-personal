"""Release readiness and immutable artifact validation utilities."""

from .acceptance import reduce_matrix
from .manifest import ManifestValidation, validate_manifest

__all__ = ["ManifestValidation", "reduce_matrix", "validate_manifest"]
