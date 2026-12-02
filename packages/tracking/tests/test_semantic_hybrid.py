from __future__ import annotations

from football_tracking.contracts import EventStatus
from football_tracking.semantic import HybridVlmPolicy, SemanticProviderRequest
from football_tracking.semantic.contracts import ReasonCode
from football_tracking.semantic.provider import LocateAnythingBoundaryProvider, MockSemanticProvider, ProviderRegistry
from football_tracking.semantic.router import HybridSemanticRouter


def request():
    return SemanticProviderRequest.from_wire_payload({"session_id":"s","frame_id":1,"track_id":2,"image":"x","evidence_refs":["e"],"evidence_frames":[1]})


def test_locate_is_disabled_without_loading_model():
    provider = LocateAnythingBoundaryProvider(HybridVlmPolicy())
    result = provider.infer(request())
    assert result.reason_code is ReasonCode.FEATURE_FLAGGED
    assert result.status is EventStatus.UNKNOWN


def test_mock_requires_explicit_opt_in():
    policy = HybridVlmPolicy(allow_mock_provider=False)
    registry = ProviderRegistry({"mock": MockSemanticProvider(status=EventStatus.CANDIDATE, label="car")})
    result = HybridSemanticRouter(registry, policy).execute(request())
    assert result.status is EventStatus.UNKNOWN
    policy = HybridVlmPolicy(allow_mock_provider=True, primary_provider="mock", fallback_provider="mock")
    result = HybridSemanticRouter(registry, policy).execute(request())
    assert result.provider == "mock"
    assert result.status is EventStatus.CANDIDATE
