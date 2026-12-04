# RC1 Resource and Hardware Evidence Plan

The current repository/CI environment does not provide the target RTX or Jetson
hardware. The release status is therefore **`HARDWARE_REQUIRED`**, not a zero-valued
benchmark and not a production performance claim.

## Required profiles

Run the same bounded workload on CPU, the target RTX 8 GB profile, the supported larger
CUDA profile (if applicable), and each target Jetson SKU. Record driver/CUDA/TensorRT
versions, model/checkpoint digests, processor version, code commit, config hash, and
hardware identity in every report.

## Required telemetry

Each profile must include p50/p95 end-to-end latency, frame age, queue age, time-to-label,
processing FPS, dropped frames, VRAM/RAM/CPU utilization, OOM count, concurrency,
soak duration, and restart/recovery time. Repeat each profile and preserve raw telemetry
and a canonical report digest outside git. A clean restart and service reconnect must be
observed; one short synthetic run is insufficient.

`tools/release/hardware_benchmark.py` validates this schema. It returns
`HARDWARE_REQUIRED` when target identity or any required metric is missing. Mock smoke
schemas may test tooling only and must not be attached as release evidence.
