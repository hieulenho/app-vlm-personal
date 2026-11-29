# System architecture

The app is a split service system. The gateway owns the public API contract and session orchestration; YOLO owns detection, TrackTrack owns motion/appearance association, and Qwen owns asynchronous semantic refinement. The tracker returns raw and canonical identity metadata. The gateway keys semantic history by canonical identity and retains raw IDs for diagnostics.

The frontend runs on the development laptop. `getDisplayMedia` is explicitly user-authorized and only the selected monitor is sent into the same detect endpoint used by uploaded video. MySQL/MinIO remain optional persistence services and are not involved in frame inference.
