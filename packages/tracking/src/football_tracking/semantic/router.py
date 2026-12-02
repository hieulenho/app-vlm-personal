"""Deterministic hybrid provider router."""
from __future__ import annotations
from .config import HybridVlmPolicy
from .contracts import EventStatus, ReasonCode, RoutingDecision, SemanticProviderRequest, SemanticProviderResult
from .provider import ProviderRegistry

class HybridSemanticRouter:
    def __init__(self, registry: ProviderRegistry, policy: HybridVlmPolicy): self.registry, self.policy = registry, policy
    def route(self, request: SemanticProviderRequest) -> RoutingDecision:
        requested = request.requested_provider
        candidates = [requested] if requested else [self.policy.primary_provider]
        if self.policy.fallback_provider not in candidates: candidates.append(self.policy.fallback_provider)
        blocked=[]
        for name in candidates:
            provider=self.registry.get(name)
            if provider is None: blocked.append(f"{name}:unavailable"); continue
            health=provider.health()
            if not health.ready and name != self.policy.primary_provider: blocked.append(f"{name}:{health.reason_code.value}"); continue
            if name == "mock" and not self.policy.allow_mock_provider: blocked.append("mock:disabled"); continue
            return RoutingDecision(name, ReasonCode.EXPLICIT_PROVIDER_SELECTED if requested else ReasonCode.PRIMARY_SELECTED, requested, name != candidates[0], tuple(candidates), tuple(blocked))
        return RoutingDecision("", ReasonCode.FALLBACK_TO_UNKNOWN, requested, False, tuple(candidates), tuple(blocked))
    def execute(self, request: SemanticProviderRequest) -> SemanticProviderResult:
        decision=self.route(request)
        if not decision.selected_provider:
            return SemanticProviderResult(request_id=request.request_id,session_id=request.session_id,canonical_track_id=request.canonical_track_id,frame_id=request.frame_id,track_id=request.track_id,generation_id=request.generation_id,label_revision=request.label_revision,provider="none",model_id="none",status=EventStatus.UNKNOWN,reason_code=decision.reason_code,evidence_refs=request.evidence_refs,evidence_frames=request.evidence_frames,routing=decision,detail=";".join(decision.blocked_reasons))
        result=self.registry.get(decision.selected_provider).infer(request)
        return SemanticProviderResult(**{**result.__dict__, "routing": decision})
