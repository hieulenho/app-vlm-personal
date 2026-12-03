# API Contracts (`api_contract.v1`)

Phase 9 keeps `vlm.split.v1` and all legacy track fields. New envelopes and review mutations use `api_contract.v1`/`review_contract.v1` with request/correlation IDs, session/generation, status, timestamps, provenance, and stable error codes.

Review mutations require actor, reason, expected revision, idempotency key, and evidence refs for verification/correction. A missing review store is returned as `STORAGE_UNAVAILABLE`; the API never claims success without persistence. Tracebacks, secrets, raw media, prompts, and internal paths are not returned.
