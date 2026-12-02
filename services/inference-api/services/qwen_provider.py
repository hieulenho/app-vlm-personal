"""Provider adapter around the existing QwenBackend lifecycle."""
from __future__ import annotations
import json
import threading
from datetime import UTC, datetime
from typing import Any

from football_tracking.contracts import EventStatus
from football_tracking.semantic.contracts import ProviderCapabilities, ProviderHealth, ProviderStatus, ReasonCode, SemanticProviderRequest, SemanticProviderResult
from .qwen_backend import QwenBackend
from .inference_config import profile_for_request
from integration import compact_labels

class QwenProvider:
    name="qwen"
    def __init__(self, backend: QwenBackend|None=None): self.backend=backend or QwenBackend(); self.lock=threading.RLock()
    def capabilities(self): return ProviderCapabilities(supported_tasks=("classify_attribute","verify_track"), supports_fine_labels=True, supports_attributes=True, estimated_vram_mb=4600, license_id="qwen3-vl", production_approved=True)
    def health(self): return ProviderHealth(self.name, ProviderStatus.READY if self.backend.model_loaded else ProviderStatus.DEGRADED, bool(self.backend.model_loaded), bool(self.backend.model_loaded))
    def infer(self, request: SemanticProviderRequest) -> SemanticProviderResult:
        started=datetime.now(UTC).isoformat()
        try:
            profile=profile_for_request({"variant":request.variant})
            with self.lock:
                self.backend.prepare(profile)
                raw=self.backend.run({"batch_id":request.request_id,"track_id":request.track_id,"frame_index":request.frame_id,"label_revision":request.label_revision,"evidence_frames":list(request.evidence_frames),"evidence_refs":list(request.evidence_refs),"image_paths":[],"semantic_task":request.semantic_task,"image":request.image_b64})
            expanded=compact_labels.expand_answers({"batches":[raw]}, [{"track_id":request.track_id,"frame_index":request.frame_id}])["batches"][0]
            row=dict((json.loads(expanded["answer"]).get("track_predictions") or [{}])[0])
            label=str(row.get("class_label","unknown")); confidence=float(row.get("confidence",0)); accepted=label.casefold() != "unknown" and confidence >= float(request.semantic_task.get("unknown_threshold",.75))
            status=EventStatus.CANDIDATE if accepted else EventStatus.UNKNOWN
            return SemanticProviderResult(request_id=request.request_id,session_id=request.session_id,canonical_track_id=request.canonical_track_id,frame_id=request.frame_id,track_id=request.track_id,generation_id=request.generation_id,label_revision=request.label_revision,provider=self.name,model_id=profile.model_id,model_version=profile.model_id,quantization=profile.quantization,status=status,accepted=False,class_label=label if accepted else "unknown",fine_label=str(row.get("fine_label","unknown")),fine_accepted=False,attributes=dict(row.get("attributes") or {}),confidence=confidence,uncertainty=max(0,1-confidence),evidence_refs=request.evidence_refs,evidence_frames=request.evidence_frames,taxonomy_version=request.taxonomy_version,prompt_version=request.prompt_version,timing={"started":started,"completed":datetime.now(UTC).isoformat()})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            return SemanticProviderResult(request_id=request.request_id,session_id=request.session_id,canonical_track_id=request.canonical_track_id,frame_id=request.frame_id,track_id=request.track_id,generation_id=request.generation_id,label_revision=request.label_revision,provider=self.name,model_id="qwen",status=EventStatus.UNKNOWN,reason_code=ReasonCode.PARSE_ERROR,evidence_refs=request.evidence_refs,evidence_frames=request.evidence_frames,detail=str(exc))
        except Exception as exc:
            return SemanticProviderResult(request_id=request.request_id,session_id=request.session_id,canonical_track_id=request.canonical_track_id,frame_id=request.frame_id,track_id=request.track_id,generation_id=request.generation_id,label_revision=request.label_revision,provider=self.name,model_id="qwen",status=EventStatus.UNKNOWN,reason_code=ReasonCode.PROVIDER_ERROR,evidence_refs=request.evidence_refs,evidence_frames=request.evidence_frames,detail=str(exc))
    def close(self): self.backend.close()
