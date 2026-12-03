# Model Registry

The file registry is an offline/admin CI abstraction with schema `model_registry.v1`; it is explicitly `PRODUCTION_PENDING`. It stores immutable artifact hashes, lineage, taxonomy/prompt versions, dataset/training references, license and resource metadata, stage, rollback target, and active task pointers.

Lifecycle transitions require explicit actor, reason, benchmark evidence, and valid prior stage. Hash mismatch or missing metadata blocks use. The registry does not replace service-owned inference configuration or load a model in the realtime frame path.
