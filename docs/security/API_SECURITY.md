# API Security

FastAPI API-key enforcement is opt-in via `VLM_AUTH_MODE=required` and `VLM_API_KEY`; health/readiness remain probeable. Review mutations require `VLM_REVIEW_TOKEN` and fail closed when unset. Private service token propagation uses `VLM_INTERNAL_TOKEN` and constant-time comparison at the receiving boundary when enabled.

CORS defaults to explicit local origins and does not combine wildcard origins with credentials. Production deployments must provide an allowlist, TLS, authenticated service boundaries, and authorization for review/admin mutations. Error responses are generic and correlation-aware.
