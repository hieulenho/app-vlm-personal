# Data flow and latency

1. Browser captures the selected display or uploaded video frame.
2. The client downsizes/encodes a frame according to the selected latency preset.
3. Only one inference request is in flight; newer frames replace stale work.
4. Gateway calls YOLO, then tracker, then schedules Qwen evidence asynchronously.
5. Tracker emits canonical `track_id` plus `raw_track_id` and identity diagnostics.
6. Qwen results update the canonical semantic cache when they complete.

No implementation can guarantee a fixed FPS across hardware. Latest-frame mode guarantees bounded freshness rather than processing every historical frame. Operators should watch capture FPS, inference RTT, frame age, dropped frames and Qwen queue state.
