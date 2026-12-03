# Logging and Metrics

Inference request logs use structured fields: correlation/request ID, route, source/actor, session/generation, status, error code, and duration. Redaction removes image/frame/base64, prompt, token, secret, password, authorization, and cookie payloads. Full exception details stay server-side and are not returned to clients.

Safe diagnostics should cover frame/detection/tracking/evidence/semantic/memory/decision timing, queue age/pending/saturation, retries/timeouts/stale/fallback, provider/storage/reconciliation failures, state rates, review actions, and resource/model readiness. Missing telemetry is not a zero and raw media is never logged.
