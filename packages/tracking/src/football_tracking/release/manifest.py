"""Strict validation for release manifests without inventing artifact evidence."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "release_manifest.v1"
PENDING = "PRODUCTION_PENDING"


@dataclass(frozen=True)
class ManifestValidation:
    """Machine-readable result of candidate or strict manifest validation."""

    status: str
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    checked_fields: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "checked_fields": list(self.checked_fields),
        }


def canonical_sha256(value: Any) -> str:
    """Hash JSON deterministically, independent of whitespace or key order."""

    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def file_sha256(path: str | Path) -> str:
    """Hash a repository-owned file without loading it into memory."""

    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load and type-check a release manifest."""

    manifest_path = Path(path)
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid release manifest JSON: {manifest_path}") from exc
    if not isinstance(payload, dict):
        raise ValueError("release manifest root must be an object")
    return payload


def validate_manifest(
    manifest: dict[str, Any],
    *,
    strict: bool = False,
    expected_commit: str | None = None,
) -> ManifestValidation:
    """Validate release identity and immutable evidence.

    Candidate mode reports missing production evidence honestly. Strict mode is intended
    for a release pipeline and rejects mutable tags, null digests, and missing hashes.
    """

    errors: list[str] = []
    warnings: list[str] = []
    checked: list[str] = []
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    checked.append("schema_version")

    images = manifest.get("release_images")
    if not isinstance(images, dict) or not images:
        errors.append("release_images must contain every deployable image")
    else:
        for name, image in images.items():
            checked.append(f"release_images.{name}")
            if not isinstance(image, dict):
                errors.append(f"release_images.{name} must be an object")
                continue
            repository = image.get("repository")
            tag = image.get("tag")
            digest = image.get("digest")
            if not repository:
                errors.append(f"release_images.{name}.repository is required")
            if not tag or str(tag).lower() == "latest":
                message = f"release_images.{name}.tag must be immutable (not latest)"
                (errors if strict else warnings).append(message)
            if not _is_digest(digest):
                message = f"release_images.{name}.digest must be sha256"
                (errors if strict else warnings).append(message)
            base_digest = image.get("base_digest")
            if strict and not _is_digest(base_digest):
                errors.append(f"release_images.{name}.base_digest must be sha256")

    required_hashes = (
        "dependency_manifest_hash",
        "compose_config_hash",
        "config_hash",
    )
    for field_name in required_hashes:
        checked.append(field_name)
        if not _is_digest(manifest.get(field_name)):
            message = f"{field_name} is missing or not sha256"
            (errors if strict else warnings).append(message)

    models = manifest.get("model_revisions")
    checked.append("model_revisions")
    if not isinstance(models, list) or not models:
        (errors if strict else warnings).append("model_revisions must contain pinned model evidence")
    else:
        for index, model in enumerate(models):
            if not isinstance(model, dict):
                errors.append(f"model_revisions[{index}] must be an object")
                continue
            for key in ("model_id", "revision", "checkpoint_hash", "tokenizer_version"):
                if not model.get(key):
                    (errors if strict else warnings).append(f"model_revisions[{index}].{key} is required")

    for field_name in ("taxonomy_version", "prompt_version", "embedding_version", "git_commit"):
        checked.append(field_name)
        if not manifest.get(field_name):
            (errors if strict else warnings).append(f"{field_name} is required")
    if expected_commit and manifest.get("git_commit") != expected_commit:
        errors.append("git_commit does not match expected commit")

    for field_name in ("license_manifest", "sbom_reference"):
        checked.append(field_name)
        if not manifest.get(field_name):
            (errors if strict else warnings).append(f"{field_name} is required")

    if strict and manifest.get("status") != "READY_FOR_V1.0":
        errors.append("strict release manifest status must be READY_FOR_V1.0")
    if errors:
        status = "FAIL"
    elif warnings:
        status = PENDING
    else:
        status = "PASS"
    return ManifestValidation(status, tuple(errors), tuple(warnings), tuple(checked))


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)
