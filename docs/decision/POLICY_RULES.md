# Decision Policy Rules (`decision_policy.v1`)

Rules run in deterministic order. The evaluator is side-effect-free.

| Order | Condition | Action/status | Reason |
|---|---|---|---|
| 1 | Generation/session mismatch | `stale` / `stale` | `STALE_GENERATION` |
| 2 | Timeout within retry budget | `defer` / `pending` | `TIMEOUT` |
| 3 | Retry budget exhausted | `unknown` / `unknown` | `RETRY_LIMIT` |
| 4 | License/provider/resource unavailable | `defer` / `pending` | provider/license/resource/queue reason |
| 5 | Taxonomy mismatch | `reject` / `rejected` | `TAXONOMY_MISMATCH` |
| 6 | Selected evidence missing, weak, or stale | `retry_evidence` or `unknown` | `EVIDENCE_INSUFFICIENT` |
| 7 | Identity ambiguous/low confidence | `candidate` / `candidate` | `IDENTITY_UNCERTAIN` |
| 8 | Semantic unknown or parse-safe unknown | `unknown` / `unknown` | `SEMANTIC_UNKNOWN` |
| 9 | Semantic confidence low/high uncertainty | `candidate` / `candidate` | `SEMANTIC_CONFIDENCE_LOW` |
| 10 | Retrieval top matches are ambiguous | `candidate` / `candidate` | `RETRIEVAL_AMBIGUOUS` |
| 11 | Good semantic/evidence gates but human review required | `accept` / `candidate` | `HUMAN_REVIEW_REQUIRED` |
| 12 | All gates pass and explicit review prerequisite is configured | `accept` / `verified` | `DECISION_ACCEPTED` |

Similarity is never ground truth. Missing or degraded memory does not reduce safety gates or block tracking. A verified result requires selected evidence and an explicit verification prerequisite; providers cannot create that prerequisite.
