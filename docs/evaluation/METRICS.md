# Metrics

## Detection

Report precision, recall, F1, AP/mAP at supported IoU thresholds, per-class results and optional object-size, low-light and crowded-scene breakdowns. Ignored regions and unannotated frames are excluded, not counted as false negatives.

## Tracking and identity

Use MOT/TrackEval where available for HOTA, IDF1, IDSW, MOTA, fragmentation and track precision/recall. Keep raw tracker IDs, session-scoped canonical IDs and ground-truth IDs separate. Identity review reports false-link rate, missed-link rate, reattach precision/recall and cross-session violations.

## Semantics

Evaluate parent class, subtype and color independently with accuracy, macro-F1, per-class precision/recall, coverage, selective accuracy and confusion matrices. Score explicit `unknown`; exclude `not_visible` and `not_annotated`. Report unknown precision/recall, false-accept rate, calibration ECE/Brier and confidence bins when confidence is available. Missing real facets produce `DATA_REQUIRED`, not zero accuracy.

## Runtime

Record detection/tracking/semantic latency, p50/p95/p99, queue/frame age, time-to-label, CPU, RAM, GPU peak and OOM count. Missing telemetry is `not_measured`; no resource number is fabricated.
