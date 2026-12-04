"""Validate rollback targets without changing a live deployment."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def target_digest(target: dict[str, Any]) -> str:
    values = "\n".join(str(target.get(key, "")) for key in (
        "release_id", "image_digest", "model_revision", "config_hash", "taxonomy_version",
    ))
    return hashlib.sha256(values.encode()).hexdigest()


def validate_rollback_target(target: dict[str, Any]) -> dict[str, Any]:
    required = ("release_id", "image_digest", "model_revision", "config_hash", "taxonomy_version")
    missing = [key for key in required if not target.get(key)]
    immutable = all(str(target.get(key, "")).startswith("sha256:") for key in ("image_digest",))
    if missing or not immutable:
        return {"status": "PRODUCTION_PENDING", "valid": False, "missing": missing or ["immutable image digest"]}
    return {"status": "DRY_RUN_PASS", "valid": True, "target_digest": target_digest(target)}


def rollback_dry_run(current: dict[str, Any], target: dict[str, Any], *, apply: bool = False) -> dict[str, Any]:
    validation = validate_rollback_target(target)
    if not validation["valid"]:
        return {**validation, "current_preserved": True, "applied": False}
    if not apply:
        return {**validation, "current_preserved": True, "applied": False}
    if not current.get("actor") or not current.get("reason") or not current.get("evidence"):
        return {"status": "FAIL", "current_preserved": True, "applied": False, "reason": "actor, reason, and evidence are required"}
    return {**validation, "current_preserved": True, "applied": True}
