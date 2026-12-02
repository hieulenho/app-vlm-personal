# Hybrid Provider Architecture

The semantic boundary is provider-neutral:

```text
Evidence + track context -> SemanticProviderRequest -> Router -> Provider -> SemanticProviderResult
```

Qwen remains the primary semantic provider and uses the existing persistent `QwenBackend` lifecycle. The deterministic mock provider is test-only. LocateAnything is represented by a capability/license boundary and is disabled by default; it is suitable for explicitly gated deferred grounding only, not every realtime frame.

Providers do not write UI state, Object Memory, or persistent IDs. Results carry status, confidence, uncertainty, evidence refs, provenance, timing and reason codes. `verified` remains outside provider responsibility.
