# Routing and Escalation

Phase 7 consumes normalized Phase 5 provider results and health/routing metadata. It does not call providers from the UI or bypass provider license/resource gates.

- Provider unavailable, license-blocked, timeout, or queue overload yields bounded `defer`/retry or `unknown` after the retry limit.
- Selected evidence is required before semantic acceptance can be considered.
- Phase 6 retrieval is verified-only and advisory. A clear verified match may be recorded in provenance; ambiguous or degraded retrieval yields candidate/unknown, never an automatic identity merge or verification.
- Human review is an explicit external prerequisite. `DecisionPolicy` cannot simulate a reviewer.
- Decision processing is opt-in and asynchronous; detection/tracking remains available when providers, memory, or decision runtime fail.
