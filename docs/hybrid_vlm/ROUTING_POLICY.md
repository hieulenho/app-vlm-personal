# Routing Policy

Default route: Qwen for semantic classification/attributes when selected evidence exists. LocateAnything is conditional on explicit feature, license, trust-remote-code, dependency, VRAM and co-residency gates. Mock is available only when explicitly enabled for tests.

Router reason codes explain primary selection, explicit selection, fallback, feature flag, license block, unsupported capability, resource limits, provider health and queue limits. A strict fail-closed policy may return unknown rather than fallback for an explicitly blocked provider.

Precedence is explicit runtime override > environment (`VLM_*`) > task/deployment policy > code default. Bounded in-flight work, cooldown, timeout and generation/session fencing preserve realtime tracking.
