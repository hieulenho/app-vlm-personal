# Failure Modes

| Failure | Normalized behavior |
|---|---|
| Invalid evidence/request | `unknown`, `EVIDENCE_REJECTED` or provider validation error |
| Qwen parser error | `unknown`, `PARSE_ERROR`, no fabricated label |
| Provider timeout/OOM | `unknown`, `PROVIDER_TIMEOUT`/`PROVIDER_ERROR`, bounded retry/backoff |
| Queue full/cooldown | request dropped or deferred; tracking output remains available |
| Locate feature disabled | `unknown`, `FEATURE_FLAGGED` |
| Locate license/trust code blocked | `unknown`, `LICENSE_BLOCKED`/`TRUST_REMOTE_CODE_BLOCKED` |
| Locate VRAM/dependency unavailable | `unknown`, `VRAM_BUDGET_EXCEEDED`/`DEPENDENCY_MISSING` |
| Stale generation/session/revision | result discarded; newer cache is not overwritten |

Health endpoints do not load models. Provider lifecycle reuses loaded Qwen sessions and closes them explicitly. No provider failure blocks detector/tracker response publication.
