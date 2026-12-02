# Model License Matrix

| Provider | Model/profile | Runtime status | License gate | Default production |
|---|---|---|---|---|
| Qwen | `Qwen/Qwen3-VL-2B-Instruct` / `vlm_qwen2b` | Implemented via existing QwenBackend | Review upstream model license before redistribution | Existing approved profile |
| Qwen | `Qwen/Qwen3-VL-4B-Instruct` / `vlm_qwen4b` | Implemented via existing QwenBackend | Review upstream model license before redistribution | Existing approved profile |
| LocateAnything | `nvidia/LocateAnything-3B` | Feature-gated boundary only; no default load | NVIDIA license, optional dependencies, trust_remote_code and VRAM review required | Disabled / LICENSE_REVIEW_REQUIRED |
| Mock | deterministic internal provider | Test-only | Internal mock | Never production |

Phase 5 adds no weights or cache. LocateAnything is not silently downloaded, imported, or used as a verified semantic provider.
