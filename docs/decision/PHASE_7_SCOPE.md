# Phase 7 Scope

## Implemented in this phase

- Deterministic, versioned rule policy and explicit state transition validation.
- Bounded asynchronous orchestration with generation/session/revision safeguards and structured traces.
- Provider/evidence/retrieval input boundaries and additive compatibility metadata.

## Feature-flagged

Decision runtime modes are `off`, `shadow`, and `enforce`; safe deployment defaults to off. Enforce mode still requires explicit verification prerequisites for `verified`.

## Degraded/research-only

Provider, queue, resource, or memory failures degrade to traced defer/candidate/unknown outcomes. Unverified retrieval is research-only and cannot affect production decisions.

## DATA_REQUIRED / human review

Production decision quality, calibration, and accuracy require reviewed decision ground truth. Human verification is an explicit prerequisite and is never simulated by this policy.

## Out of scope

No trained Decision Model, continual learning, autonomous behavior, vehicle control, braking, route planning, automatic cross-session merge, automatic verified memory, or raw media/weights/secrets/runtime artifacts.
