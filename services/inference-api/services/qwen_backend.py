"""Local Qwen inference and its single-model lifecycle."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .inference_config import InferenceProfile
from .runtime import tracking_root


def _config_for(profile: InferenceProfile) -> Any:
    import yaml
    from football_tracking.vlm.config import load_vlm_tracking_config

    root = tracking_root()
    output = Path(os.environ.get("SPLIT_RUNTIME_DIR", "/app/data/split-runtime")) / "qwen"
    output.mkdir(parents=True, exist_ok=True)
    config_path = output / "qwen-service.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "input": {
                    "source_video": str(output / "source.mp4"),
                    "tracked_video": None,
                    "tracks": str(output / "tracks.txt"),
                    "metadata": None,
                },
                "output": {"dir": str(output / "runs")},
                "sampling": {
                    "max_keyframes": 1,
                    "max_tracks": 1,
                    "max_crops_per_track": 1,
                    "max_model_images": 1,
                    "max_tracks_per_batch": 1,
                    "crop_padding": 0.05,
                    "crop_output_size": 512,
                },
                "model": {
                    "provider": "qwen",
                    "model_id": profile.model_id,
                    "device": os.environ.get("VLM_DEVICE", "auto"),
                    "torch_dtype": profile.torch_dtype,
                    "quantization": profile.quantization,
                    "max_new_tokens": 48,
                    "image_max_pixels": 131072,
                    "run_model": True,
                },
                "prompt": {"output_schema": "dynamic", "task": ""},
                "runtime": {"overwrite": True},
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    return load_vlm_tracking_config(
        config_path,
        overrides={
            "run_model": True,
            "model_id": profile.model_id,
            "quantization": profile.quantization,
            "torch_dtype": profile.torch_dtype,
        },
    )


class QwenBackend:
    """Reuse the current model; release it before loading a different one.

    The caller serializes model loading and generation.
    """

    def __init__(self) -> None:
        self._session: Any | None = None
        self._config: Any | None = None
        self._key: tuple[str, str, str] | None = None

    @property
    def model_loaded(self) -> str | None:
        key = self._key
        return key[0] if key else None

    def prepare(self, profile: InferenceProfile) -> None:
        key = (profile.model_id, profile.quantization, profile.torch_dtype)
        if self._key == key:
            return
        self.close()
        config = _config_for(profile)
        from football_tracking.vlm.qwen_runner import QwenVlmBatchSession

        session = QwenVlmBatchSession(config)
        try:
            session.__enter__()
        except Exception:
            session.close()
            raise
        self._session, self._config, self._key = session, config, key

    def run(self, job: dict[str, Any]) -> dict[str, Any]:
        if self._session is None:
            raise RuntimeError("Qwen backend is not loaded")
        return self._session.run(self._config, [job])["batches"][0]

    def close(self) -> None:
        session = self._session
        self._session = self._config = self._key = None
        if session is not None:
            session.close()
