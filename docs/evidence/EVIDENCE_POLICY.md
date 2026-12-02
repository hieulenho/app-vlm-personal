# Evidence Policy

`EvidencePolicy` defaults are conservative: maximum two evidence records per track, minimum 24x24 crop, quality threshold 0.25, 12-frame interval, near-duplicate threshold 0.08, replacement margin 0.08, 16-record history, 180-frame TTL and two pending evidence jobs.

Resolution precedence is:

```text
explicit runtime override > EVIDENCE_* environment variable > task YAML semantic field > code default
```

Equivalent existing task fields are reused: `max_evidence_images`, `minimum_crop_quality`, `evidence_interval_frames`, and `replacement_quality_margin`. The effective policy is retained by the gateway and can be logged with the semantic request. Invalid policy values fail validation rather than silently disabling bounds.

The selector never treats a candidate or rejected record as selected. It never creates a persistent object ID. Runtime image data is bounded and should be cleaned with session reset/TTL; only evidence metadata and hashes belong in reports.
