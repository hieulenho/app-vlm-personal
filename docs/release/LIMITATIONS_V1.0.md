# v1.0 Candidate Limitations

- Detection/tracking evidence is narrow historical research scope, not representative production quality.
- Subtype, color, unknown rejection, calibration, retrieval, decision, and learning quality lack reviewed real ground truth (`DATA_REQUIRED`).
- Current release manifest has null immutable image/model/dependency/config hashes (`PRODUCTION_PENDING`).
- SBOM, vulnerability/license scan, model approval, and redistribution evidence are incomplete (`LICENSE_REVIEW_REQUIRED`).
- GPU/Jetson/VRAM/RAM/OOM/soak/concurrency/end-to-end latency evidence is unavailable.
- MySQL/MinIO/Qdrant clean restore, reconciliation, canary, and immutable rollback rehearsal are not evidenced.
- Local/CI contract passes do not prove production deployment readiness.

These limitations block a production v1.0 tag. They are not silently converted to pass or zero metrics.
