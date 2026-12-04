# Production Security Evidence

## Implemented RC1 controls

- API authentication fails closed for any non-off/disabled mode, requires a Bearer
  scheme, and exposes only exact liveness/readiness paths without API credentials.
- Split detector, tracker, and semantic services enforce `X-Internal-Token` when
  configured or required; health/readiness probes remain available for orchestration.
- Internal GET probes use the no-redirect transport, preventing token replay to a
  redirect target.
- Readiness returns HTTP 503 when detector or tracker is unavailable and HTTP 200
  degraded only when the semantic dependency is unavailable.
- Detector model loading is guarded against concurrent duplicate loads.
- Correlation IDs remain part of the API observability contract.

Focused evidence: 36 inference unit tests and the RC1 release/security tests pass in the
repository environment. These are code-level checks, not a deployment authorization.

## Remaining production evidence

A staging deployment must still verify bounded uploads and decoded image dimensions,
filename/temp-file handling, SSRF allowlists and DNS/IP checks, CORS policy, private
media access, container permissions, secret/log redaction, port exposure, and legacy
.NET endpoints. Missing deployment, target infrastructure, or security review remains
**`PRODUCTION_PENDING`**; no unsupported PASS is claimed here.
