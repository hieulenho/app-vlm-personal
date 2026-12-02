# Phase 2 Post-Review

## Review scope

- Branch: `phase-2/contracts-and-ids`
- Base: `origin/main` / Phase 1 merge commit `007c41c22032d3be9f4e659f10c1fb0fdee37bc2`
- Review HEAD before this report: `440b2eb89636bcf3056f68ee72ef2a5f4584d1b2`
- Remote branch: `origin/phase-2/contracts-and-ids` points to `440b2eb`
- Review date: 2026-12-02

## Verified commit graph

`git log origin/main..HEAD` contains **7 Phase 2 commits**. Earlier descriptions saying five commits were inaccurate; this report uses the Git graph as the source of truth.

| Order | Commit | Purpose |
|---:|---|---|
| 1 | `7b4e9ac` | Define versioned inference event schemas and re-export contract types. |
| 2 | `eb61bee` | Add session-aware identity state, persistent-ID separation, and tracker output fields. |
| 3 | `5e724f4` | Namespace canonical IDs by session. |
| 4 | `a37d565` | Add contract and identity tests. |
| 5 | `0e393a4` | Decouple canonical sequence numbers from raw tracker IDs and extend identity tests. |
| 6 | `91ea1eb` | Add semantic provenance/status fields and session-generation fencing. |
| 7 | `440b2eb` | Add the legacy compatibility adapter, route pass-through fields, and contract documentation. |

The seven commits are additive and are all ancestors of the review HEAD. No reset, force push, amend, or history deletion was used.

## Files changed by Phase 2

### Contracts

- `packages/tracking/src/football_tracking/contracts/__init__.py`
- `packages/tracking/src/football_tracking/contracts/schemas.py`
- `services/inference-api/services/contracts.py`

### Identity and runtime semantics

- `packages/tracking/src/football_tracking/tracking/identity_resolver.py`
- `services/inference-api/services/tracker_service.py`
- `services/inference-api/services/semantic_service.py`
- `services/inference-api/services/gateway.py`
- `services/inference-api/app/api/routes.py`
- `services/inference-api/services/compat_adapter.py`

### Tests

- `packages/tracking/tests/test_event_contracts.py`
- `services/inference-api/tests/test_capture_regressions.py`
- `services/inference-api/tests/test_compat_adapter.py`
- `services/inference-api/tests/test_contracts.py`
- `services/inference-api/tests/test_identity_resolver.py`

### Documentation

- `docs/contracts/INFERENCE_CONTRACTS.md`
- `docs/contracts/IDENTITY_SEMANTICS.md`
- `docs/contracts/STATUS_MODEL.md`

Diff summary from `origin/main..HEAD`: **17 files, 833 insertions, 27 deletions**.

## Scope exclusion review

The Phase 2 diff does not add or modify implementation for:

- RAG;
- Qdrant;
- Object Memory;
- Decision Model training or inference;
- model weights or checkpoint artifacts;
- large UI features.

No `apps/web` source file is changed by the Phase 2 diff. Existing repository references to models, training, or runtime infrastructure are pre-existing files outside the Phase 2 diff, not new Phase 2 additions.

## Untracked and stashed files

`packages/tracking/scripts/data/README.md` was untracked before this post-review. Its filesystem modification timestamp predates Phase 2 and its content is a short, human-authored README describing existing data utilities. It is classified as a pre-existing local file, not generated output or a Phase 2 artifact.

It was not deleted and was not committed. It was preserved in a dedicated stash:

```text
stash@{0}: On phase-2/contracts-and-ids: preserve pre-phase-2 local README
```

The stash contains only this README. After stashing, `git status --short` showed no working-tree changes.

## Required verification

| Check | Result |
|---|---|
| `python -m compileall -q packages/tracking/src services/inference-api` | PASS |
| `cd packages/tracking && python -m pytest -q tests` | PASS — `647 passed in 24.56s` |
| `python -m unittest discover -s services/inference-api/tests -p "test_*.py"` from repository root | PASS — `27 tests`, `OK` |
| `node services/inference-api/tests/test_capture_browser.cjs` | PASS |
| `git diff --check` | PASS |
| final `git status --short --branch` before this report | PASS — clean, branch at remote HEAD |

The first post-stash attempts for unittest and Node were run from the wrong working directory after pytest changed the shell directory; those failures were path-resolution errors. The required commands were rerun from the correct repository root using an absolute path and passed.

## Local environment blockers

The host does not provide the tools needed for these additional checks:

- .NET Release build: no .NET SDK installed (`No .NET SDKs were found`).
- Docker Compose validation: Docker CLI unavailable (`docker: command not found`).

These are local host blockers, not reported code failures. They were also documented during the Phase 1 container/CI workflow.

## Pull request and CI status

A GitHub API query for:

```text
/repos/hieulenho/app-vlm-personal/pulls?head=hieulenho:phase-2/contracts-and-ids&base=main&state=all
```

returned an empty list (`[]`). Therefore no Phase 2 pull request currently exists. Since no PR exists, there is no corresponding Phase 2 GitHub Actions check run to verify. The branch is pushed, but remote CI status for Phase 2 is **unknown/not started**.

## Verdict

# NEEDS_REVIEW

The local code and required Python/browser checks pass, the working tree is clean, and the pre-existing README is safely stashed. Phase 2 must **not** be marked completed because the required pull request has not been created and GitHub Actions has not been confirmed green for this branch. A PR into `main` must be opened and all checks must pass before changing this verdict to `PASS`.
