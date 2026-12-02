# Security and Retention

Evidence storage is private by default. Phase 6 never applies an anonymous public-read bucket policy. MinIO/S3 deployments require configured credentials and private networking; remote Qdrant requires authentication and TLS. No endpoint, credential, token, database, vector collection, media, or model artifact belongs in git.

Evidence and candidate memory must have bounded size and retention. Deletion is a tombstone/invalidation workflow first; vector deletion is idempotent and retrieval re-checks relational state so stale vectors cannot leak into production context. Hard purge is an explicit retention operation, not an inference side effect.

The legacy .NET `DoiTuong` manual-save path is separate and is not the source of automatic object memory. Operators must explicitly review verification and candidate links.
