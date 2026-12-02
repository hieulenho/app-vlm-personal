"""Configuration for selectable semantic inference backends.

The gateway chooses a stable variant name. The inference service owns the
provider-specific model settings so callers do not need to know checkpoint,
quantization, or framework details.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class InferenceProfile:
    """Provider settings resolved inside the inference service."""

    variant: str
    model_id: str
    quantization: str
    torch_dtype: str
    provider: str = "qwen"
    estimated_vram_mb: int = 4600


DEFAULT_VARIANT = "vlm_qwen2b"

# Each entry is (environment suffix, default checkpoint, default quantization).
# The suffix follows the existing deployment variable names, e.g.
# VLM_MODEL_ID_4B and VLM_QUANTIZATION_4B.
_PROFILES = {
    DEFAULT_VARIANT: ("", "Qwen/Qwen3-VL-2B-Instruct", "none"),
    "vlm_qwen4b": ("_4B", "Qwen/Qwen3-VL-4B-Instruct", "8bit"),
}


def resolve_profile(variant: str = DEFAULT_VARIANT) -> InferenceProfile:
    """Resolve a public variant into provider settings.

    Environment variables are deliberately resolved here, at the inference
    boundary. This keeps the gateway and tracking pipeline independent from
    model-specific configuration while retaining the existing variant names.
    """
    normalized = (variant or DEFAULT_VARIANT).strip().lower()
    if normalized not in _PROFILES:
        raise ValueError(f"Unsupported inference variant: {variant}")
    suffix, default_model_id, default_quantization = _PROFILES[normalized]
    return InferenceProfile(
        variant=normalized,
        model_id=os.environ.get(f"VLM_MODEL_ID{suffix}", "").strip() or default_model_id,
        quantization=os.environ.get(f"VLM_QUANTIZATION{suffix}", "").strip() or default_quantization,
        torch_dtype=(os.environ.get(f"VLM_TORCH_DTYPE{suffix}", "").strip()
                     or os.environ.get("VLM_TORCH_DTYPE", "").strip() or "float16"),
    )


def configured_model_ids() -> list[str]:
    """Return unique checkpoints required by all configured local profiles."""
    values = [resolve_profile(variant).model_id for variant in _PROFILES]
    return list(dict.fromkeys(values))


def profile_for_request(payload: dict[str, Any]) -> InferenceProfile:
    if "variant" in payload:
        variant = payload["variant"]
        if not isinstance(variant, str) or not variant.strip():
            raise ValueError("variant must be a nonempty string")
        return resolve_profile(variant)

    # Old gateways sent a model ID. Match only known checkpoints; runtime
    # settings still come from the service, never from the request.
    model_id = payload.get("model_id")
    if not model_id:
        return resolve_profile()
    for variant in _PROFILES:
        profile = resolve_profile(variant)
        if profile.model_id == model_id:
            return profile
    raise ValueError("Legacy model ID is not configured in the inference service")
