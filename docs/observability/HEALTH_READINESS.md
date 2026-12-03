# Health and Readiness

`/api/v1/health` is a fast liveness probe and does not load models. `/api/v1/ready` reports bounded dependency readiness: detector/tracker are core; semantic may be degraded without making tracking unavailable. Split-service probes retain their own liveness/readiness/model-ready distinctions.

Health responses use `observability_contract.v1`, dependency/model statuses, timestamp, and safe error codes. Diagnostics must not expose secrets, paths, raw media, or prompts.
