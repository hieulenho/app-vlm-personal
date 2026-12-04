# Release Manifest v1.0 Candidate

## Status

`PRODUCTION_PENDING` — not a production release manifest.

- Release version: `v1.0.0` (candidate only; no tag created)
- Accepted/base commit: `a542a59b44d8ad953c476b1401b5a0a9fb85ce11`
- Phase 10 post-merge CI: `47197337500`, success
- Image tags/digests: **pending**; current release manifest JSON contains null values
- Base image digests: **pending**
- Dependency lock/constraint hash: **pending**
- Model IDs/revisions/checkpoint hashes: **pending/approval required**
- Processor/tokenizer/embedding versions: **pending**
- Taxonomy: `taxonomy.v1` / `traffic.vehicle.v1`
- Prompt/schema versions: Phase 5–8 contracts documented in Phase 11 audit
- Dataset snapshots: no reviewed production snapshot
- Benchmark artifacts: narrow historical research report and synthetic fixture reports only
- Hardware support: CPU/mock engineering checks; target GPU/Jetson acceptance `DATA_REQUIRED`
- License approvals/SBOM: `LICENSE_REVIEW_REQUIRED` / pending
- Rollback target: no immutable production release target

Populate this manifest only from a release pipeline that records immutable digests, hashes, approvals, scan outputs, and artifact URLs. Do not add weights, caches, media, credentials, or generated large outputs to git.
