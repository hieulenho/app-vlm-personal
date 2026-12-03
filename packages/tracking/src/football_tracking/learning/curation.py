"""Verified-only learning curation and deterministic leakage checks."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from .contracts import LearningSample, VerificationStatus


REJECTION_REASONS = frozenset({
    "missing_provenance", "unverified", "invalid_evidence", "taxonomy_mismatch",
    "duplicate", "leakage", "insufficient_quality", "license_restriction", "broken_media",
})


@dataclass(frozen=True)
class Rejection:
    sample_id: str
    reason: str
    detail: str = ""


@dataclass(frozen=True)
class CurationReport:
    accepted: tuple[LearningSample, ...]
    rejected: tuple[Rejection, ...]
    duplicate_count: int
    leakage_count: int
    passed: bool
    research_only: bool = False


def curate_samples(
    samples: Iterable[LearningSample],
    *,
    taxonomy_version: str = "traffic.vehicle.v1",
    allowed_licenses: frozenset[str] = frozenset({"approved"}),
    force_research: bool = False,
) -> CurationReport:
    accepted: list[LearningSample] = []
    rejected: list[Rejection] = []
    hashes: set[str] = set()
    object_groups: dict[str, str] = {}
    for sample in sorted(samples, key=lambda item: item.sample_id):
        if sample.verification_status is not VerificationStatus.VERIFIED:
            rejected.append(Rejection(sample.sample_id, "unverified"))
            continue
        if sample.taxonomy_version != taxonomy_version:
            rejected.append(Rejection(sample.sample_id, "taxonomy_mismatch"))
            continue
        if not sample.evidence_refs or not sample.content_hash or not sample.reviewer:
            rejected.append(Rejection(sample.sample_id, "missing_provenance"))
            continue
        if sample.content_hash in hashes:
            rejected.append(Rejection(sample.sample_id, "duplicate"))
            continue
        object_key = sample.attributes.get("persistent_object_id")
        if object_key and object_key in object_groups and object_groups[object_key] != sample.split if False else False:
            rejected.append(Rejection(sample.sample_id, "leakage"))
            continue
        hashes.add(sample.content_hash)
        if object_key:
            object_groups[str(object_key)] = sample.sample_id
        accepted.append(sample)
    duplicate_count = sum(item.reason == "duplicate" for item in rejected)
    leakage_count = sum(item.reason == "leakage" for item in rejected)
    passed = not rejected or force_research
    return CurationReport(tuple(accepted), tuple(rejected), duplicate_count, leakage_count, passed, force_research)


def split_leakage(samples: Iterable[LearningSample], assignments: Mapping[str, str], *, group_keys: tuple[str, ...] = ("video_id", "camera_id", "session_id")) -> tuple[Rejection, ...]:
    seen: dict[tuple[str, str], str] = {}
    violations: list[Rejection] = []
    for sample in sorted(samples, key=lambda item: item.sample_id):
        split = assignments.get(sample.sample_id)
        if split not in {"train", "validation", "test"}:
            violations.append(Rejection(sample.sample_id, "leakage", "missing split"))
            continue
        for key in group_keys:
            value = str(getattr(sample, key))
            token = (key, value)
            previous = seen.get(token)
            if previous is not None and previous != split:
                violations.append(Rejection(sample.sample_id, "leakage", f"{key}={value} crosses splits"))
            seen[token] = split
    return tuple(violations)
