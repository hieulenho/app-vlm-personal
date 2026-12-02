# Evidence Selection

The split realtime path is intentionally asynchronous:

```text
detection -> tracking -> publish track result -> bounded evidence offer -> selected evidence -> semantic request
```

Detection and tracking do not wait for crop scoring or Qwen. The semantic executor remains bounded; timeout/failure changes worker state and retry timing but does not remove the tracking response.

The selector clips finite boxes to image bounds, rejects empty/tiny crops, scores sharpness/size/visibility/occlusion/confidence, suppresses exact and near duplicates, enforces a minimum frame interval and replacement margin, and keeps a bounded per-session/canonical-track history. Reset clears only the relevant session history; TTL cleanup expires old records.

Current split integration uses a selected single crop for compatibility. The record still carries evidence metadata and refs so a future configured top-k panel can be added without changing identity semantics. Real production evidence-quality optimization remains `DATA_REQUIRED`; committed tests are synthetic and deterministic.
