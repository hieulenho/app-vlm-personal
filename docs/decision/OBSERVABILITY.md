# Decision Observability

Decision traces carry policy version, rule outcomes, action/status, reason codes, provider/model metadata, evidence and memory references, queue age, generation, correlation ID, and deterministic digest. Trace input is bounded and excludes raw images, secrets, and sensitive prompts.

Runtime counters should report decision/action/status/reason distributions, retry/defer/stale rates, provider fallback, retrieval hit/ambiguity/degraded states, queue age, decision latency, time-to-label, and human-review-required. Missing reviewed ground truth means no production accuracy claim; report `DATA_REQUIRED` instead.
