"""Validated hybrid provider policy with explicit precedence."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class HybridVlmPolicy:
    primary_provider: str="qwen"; fallback_provider: str="qwen"; allow_mock_provider: bool=False
    enable_locate_anything: bool=False; accept_nvidia_license: bool=False; allow_trust_remote_code: bool=False
    max_vram_mb: int=8192; allow_gpu_coresidency: bool=False; max_in_flight: int=2; max_queue_size: int=4
    request_timeout_seconds: float=180.0; provider_cooldown_seconds: float=15.0; retry_interval_frames: int=30
    min_track_age_frames: int=4; strict_fail_closed: bool=False
    def __post_init__(self):
        if self.max_vram_mb < 1 or self.max_in_flight < 1 or self.max_queue_size < 1 or self.request_timeout_seconds <= 0 or self.retry_interval_frames < 0: raise ValueError("invalid hybrid policy bounds")
        if not self.primary_provider or not self.fallback_provider: raise ValueError("provider names are required")
    @classmethod
    def from_task(cls, task: dict[str,Any]|None=None, overrides: dict[str,Any]|None=None, environ: dict[str,str]|None=None):
        task=dict(task or {}); overrides=dict(overrides or {}); environ=dict(environ or {})
        values={name:getattr(cls(),name) for name in cls.__dataclass_fields__}
        env_values = {k[len("VLM_"):].lower(): v for k, v in environ.items() if k.startswith("VLM_")}
        for source in (task.get("hybrid_vlm") or {}, task, env_values):
            for key,value in source.items():
                if key in values: values[key]=value
        values.update(overrides)
        for key in ("allow_mock_provider","enable_locate_anything","accept_nvidia_license","allow_trust_remote_code","allow_gpu_coresidency","strict_fail_closed"):
            values[key]=str(values[key]).lower() in {"1","true","yes","on"} if isinstance(values[key],str) else bool(values[key])
        for key in ("max_vram_mb","max_in_flight","max_queue_size","retry_interval_frames","min_track_age_frames"): values[key]=int(values[key])
        for key in ("request_timeout_seconds","provider_cooldown_seconds"): values[key]=float(values[key])
        return cls(**values)
    def to_dict(self): return dict(self.__dict__)
