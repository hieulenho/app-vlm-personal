"""Provider protocol, deterministic mock, and gated LocateAnything boundary."""
from __future__ import annotations

from typing import Protocol

from football_tracking.contracts import EventStatus
from .config import HybridVlmPolicy
from .contracts import ProviderCapabilities, ProviderHealth, ProviderStatus, ReasonCode, SemanticProviderRequest, SemanticProviderResult

class SemanticProvider(Protocol):
    name: str
    def capabilities(self) -> ProviderCapabilities: ...
    def health(self) -> ProviderHealth: ...
    def infer(self, request: SemanticProviderRequest) -> SemanticProviderResult: ...
    def close(self) -> None: ...

class MockSemanticProvider:
    name = "mock"
    def __init__(self, *, status: EventStatus = EventStatus.UNKNOWN, label: str = "unknown", failure: ReasonCode | None = None):
        self.status, self.label, self.failure = status, label, failure
    def capabilities(self): return ProviderCapabilities(requires_gpu=False, estimated_vram_mb=0, license_id="internal-mock", production_approved=False)
    def health(self): return ProviderHealth(self.name, ProviderStatus.READY, True, False)
    def infer(self, request):
        reason = self.failure or ReasonCode.OK
        status = EventStatus.UNKNOWN if self.failure else self.status
        return SemanticProviderResult(request_id=request.request_id, session_id=request.session_id, canonical_track_id=request.canonical_track_id, frame_id=request.frame_id, track_id=request.track_id, generation_id=request.generation_id, label_revision=request.label_revision, provider=self.name, model_id="mock", status=status, reason_code=reason, accepted=False, class_label=self.label if status is EventStatus.CANDIDATE else "unknown", evidence_refs=request.evidence_refs, evidence_frames=request.evidence_frames, taxonomy_version=request.taxonomy_version, prompt_version=request.prompt_version, detail=reason.value if self.failure else None)
    def close(self): pass

class LocateAnythingBoundaryProvider:
    name = "locate_anything"
    required_vram_mb = 4800
    def __init__(self, policy: HybridVlmPolicy, active_gpu_provider: str = "qwen", dependency_available: bool = False):
        self.policy, self.active_gpu_provider, self.dependency_available = policy, active_gpu_provider, dependency_available
    def capabilities(self): return ProviderCapabilities(supported_tasks=("phrase_grounding","verify_track"), supports_fine_labels=False, supports_attributes=False, supports_grounding=True, requires_gpu=True, requires_trust_remote_code=True, estimated_vram_mb=self.required_vram_mb, license_id="nvidia/LocateAnything-3B", production_approved=False)
    def gate(self) -> tuple[ProviderStatus, ReasonCode]:
        if not self.policy.enable_locate_anything: return ProviderStatus.DISABLED, ReasonCode.FEATURE_FLAGGED
        if not self.policy.accept_nvidia_license: return ProviderStatus.LICENSE_BLOCKED, ReasonCode.LICENSE_BLOCKED
        if not self.policy.allow_trust_remote_code: return ProviderStatus.LICENSE_BLOCKED, ReasonCode.TRUST_REMOTE_CODE_BLOCKED
        if self.active_gpu_provider == "qwen" and not self.policy.allow_gpu_coresidency: return ProviderStatus.UNAVAILABLE, ReasonCode.CO_RESIDENCY_FORBIDDEN
        if self.policy.max_vram_mb < self.required_vram_mb: return ProviderStatus.UNAVAILABLE, ReasonCode.VRAM_BUDGET_EXCEEDED
        if not self.dependency_available: return ProviderStatus.UNAVAILABLE, ReasonCode.DEPENDENCY_MISSING
        return ProviderStatus.READY, ReasonCode.OK
    def health(self):
        status, reason = self.gate()
        return ProviderHealth(self.name, status, status is ProviderStatus.READY, False, reason)
    def infer(self, request):
        status, reason = self.gate()
        return SemanticProviderResult(request_id=request.request_id, session_id=request.session_id, canonical_track_id=request.canonical_track_id, frame_id=request.frame_id, track_id=request.track_id, generation_id=request.generation_id, label_revision=request.label_revision, provider=self.name, model_id="nvidia/LocateAnything-3B", status=EventStatus.UNKNOWN, reason_code=reason, accepted=False, evidence_refs=request.evidence_refs, evidence_frames=request.evidence_frames, taxonomy_version=request.taxonomy_version, prompt_version=request.prompt_version, detail=None if status is ProviderStatus.READY else reason.value)
    def close(self): pass

class ProviderRegistry:
    def __init__(self, providers: dict[str, SemanticProvider] | None = None): self.providers = dict(providers or {})
    def register(self, provider: SemanticProvider): self.providers[provider.name] = provider
    def get(self, name: str): return self.providers.get(name)
    def health_snapshot(self): return {name: provider.health().to_dict() for name, provider in self.providers.items()}
    def close_all(self):
        for provider in self.providers.values(): provider.close()
