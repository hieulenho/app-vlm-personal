# Resource Profiles

| Profile | Model/runtime policy | Measurement status |
|---|---|---|
| CPU-only | detector/tracker CPU; semantic disabled/mock | CI/test supported |
| RTX 8GB | bounded detector + configured Qwen variant/quantization; concurrency 1 | target-specific VRAM/latency `DATA_REQUIRED` without hardware run |
| Larger CUDA | explicit GPU reservation and profile config | `DATA_REQUIRED` |
| Jetson | only ARM64/L4T-compatible images/checkpoints and explicit device profile | `DATA_REQUIRED` / unsupported until validated |

Each deployment records image size, concurrency, queue bounds, timeout, fallback, VRAM/RAM/CPU envelope, and unsupported features. No resource number is fabricated from a different device.
