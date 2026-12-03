# Dependency Pinning

Python runtime dependencies must be resolved under `packages/tracking/requirements/constraints-py312.txt`; inference images and CI should apply the same constraints where compatible. Git dependencies use commit SHAs. Release builds record generated lock/constraint hashes and NuGet restore metadata.

Model downloads require an allowlisted ID, pinned revision, offline/test mode support, and SHA-256 verification where an artifact hash is available. A missing or mismatched hash fails closed. Mutable development dependencies are not release evidence.
