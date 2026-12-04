# RC1 Release Ground-Truth Plan

## Purpose and status

This plan defines the evidence required before production quality claims. It does not
turn fixtures, model output, similarity, or a single video into ground truth. The
current status is **`DATA_REQUIRED`** because no reviewed multi-sequence package is
attached to the release candidate.

## Required corpus design

The release dataset must contain at least three independent videos or camera sessions,
with disjoint capture/session identities across train, calibration, and held-out test
splits. Every source records provenance, license/retention terms, capture timestamp,
camera/session identifier, taxonomy version, annotation package digest, and reviewer
assignment. Duplicate media, adjacent-frame leakage, and identity overlap across splits
must be audited and rejected.

Each sequence package must cover:

- frame-level vehicle boxes and tracking IDs, including human-reviewed ID switches;
- parent class, subtype, color, and explicit unknown/abstain labels;
- retrieval identity links with an independently reviewed match/non-match decision;
- decision labels, escalation/review outcome, and confidence/abstention agreement;
- difficult conditions (occlusion, lighting, blur, small objects, camera changes).

## Review and acceptance evidence

The evidence bundle must include the immutable dataset snapshot digest, annotation schema
and taxonomy versions, reviewer IDs/roles (or pseudonymous audit IDs), inter-reviewer
agreement, adjudication log, split/leakage report, sample counts by required facet, and
license/retention approval. Metrics are acceptable only when linked to model/provider
revision and checkpoint hash, tokenizer/processor version, code commit, configuration
hash, evaluation timestamp, and metric artifact digest.

Thresholds are configured in the release evaluation configuration and must be approved
before scoring. This document intentionally does not invent threshold results. Missing,
unreviewed, fixture-only, leaked, or uncalibrated evidence remains `DATA_REQUIRED`.

## Production decision rule

`READY_FOR_V1.0` requires all required facets and independent review evidence. Provider
acceptance is not human verification; similarity retrieval is advisory and cannot serve
as ground truth. Until the external package is reviewed, the RC1 acceptance matrix
must retain `DATA_REQUIRED` for detection, tracking, semantic, retrieval, and decision
gates.
