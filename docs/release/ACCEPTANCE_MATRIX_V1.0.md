# v1.0 Acceptance Matrix

Generated for Phase 11 on base `a542a59b44d8ad953c476b1401b5a0a9fb85ce11`. Each result is evidence-scoped; absent evidence is not a pass.

| ID | Gate | Evidence/command | Result | Limitation/blocker |
|---|---|---|---|---|
| B-01 | Python compile | CI compile gate on accepted merge; repeat command required | PASS (CI) | Current local tool run must be captured |
| B-02 | Tracking tests | CI tracking job; `pytest` | PASS (CI) | Test fixtures are not production data |
| B-03 | Inference tests | CI inference job; `unittest discover` | PASS (CI) | No live external services |
| B-04 | Browser contract | CI Node browser job | PASS (CI) | No full browser/device soak |
| B-05 | .NET build | CI release build | PASS (CI) | No .NET API integration test project |
| B-06 | Compose syntax | CI base compose validation | PASS (CI) | Other profiles/immutable release config not fully gated |
| D-01 | Detection quality | Reviewed multi-sequence GT + model/checkpoint hash | DATA_REQUIRED | Historical one-sequence report only |
| T-01 | Tracking quality | Reviewed multi-sequence/IDSW review and HOTA/IDF1 provenance | DATA_REQUIRED | Historical UA-DETRAC scope is narrow |
| S-01 | Semantic parent | Reviewed independent semantic GT | DATA_REQUIRED | Existing 8-track parent result is narrow |
| S-02 | Subtype/color/unknown/calibration | Reviewed labels + calibration report | DATA_REQUIRED | No representative GT |
| E-01 | Evidence quality/latency | Multi-sequence selected/rejected/duplicate report | DATA_REQUIRED | Fixture/selector tests only |
| H-01 | Hybrid provider ablation | Qwen/hybrid/provider/fallback/timeout report + license approval | LICENSE_REVIEW_REQUIRED | LocateAnything disabled/review pending |
| M-01 | Verified retrieval | Reviewed corpus/embedding manifest/Recall@k | DATA_REQUIRED | Retrieval templates intentionally exit 3 |
| A-01 | Decision quality | Reviewed decision GT/calibration | DATA_REQUIRED | Rule plumbing fixture only |
| R-01 | Realtime envelope | Target hardware p50/p95/FPS/queue/frame/OOM | DATA_REQUIRED | One historical device run is not release envelope |
| R-02 | Soak/restart/reconnect | Repeated bounded profile with telemetry | PRODUCTION_PENDING | No accepted soak artifact |
| R-03 | Backup/restore | Clean restore + hash/parity/reconciliation report | PRODUCTION_PENDING | No configured production stores |
| R-04 | Canary/rollback | Immutable staging rehearsal | PRODUCTION_PENDING | No immutable release target |
| SEC-01 | Auth/CORS/media/SSRF | Security suite + deployment evidence | PRODUCTION_PENDING | Legacy .NET/media and release controls incomplete |
| SEC-02 | License/SBOM | Completed license matrix/SBOM/scans | LICENSE_REVIEW_REQUIRED | Approval/artifacts absent |
| REL-01 | Immutable release | Populated manifest with image/model/dependency/config hashes | PRODUCTION_PENDING | Current manifest fields null |
| REL-02 | Completion gate | Six official evidence files | DATA_REQUIRED | Files absent |

## Gate rule

Any open P0 or P1, `PRODUCTION_PENDING`, `DATA_REQUIRED`, or `LICENSE_REVIEW_REQUIRED` in a mandatory production row blocks `READY_FOR_V1.0`. Existing CI PASS rows do not override missing production evidence.
