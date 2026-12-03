# Release Manifest (`release_manifest.v1`)

A release must record, outside source artifacts when necessary:

- image repository, immutable tag, digest, and base image digest;
- Python/Node/.NET versions and dependency constraint/lock hashes;
- model ID, pinned upstream revision, checkpoint SHA-256, processor/tokenizer revision;
- taxonomy, prompt, embedding, compose, and environment-config hashes;
- SBOM/license manifest references, build commit, and platform/profile.

Release profiles must reject `:latest` and unpinned model references. Development may use mutable tags only in an explicitly labeled local profile. Missing digests or hardware-specific artifacts are `PRODUCTION_PENDING`/`DATA_REQUIRED`, not silently accepted.
