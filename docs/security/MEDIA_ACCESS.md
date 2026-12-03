# Media Access

Phase 6 evidence is private-by-default and must use authenticated bounded access. Review endpoints must validate object keys/path confinement, avoid public MinIO policies, and never redirect missing media to external URLs. Metadata/content hashes are preferred over materialized media; retention/tombstones apply.

The legacy `.NET DoiTuong` catalog and its historical MinIO image proxy remain separate compatibility debt. Phase 9 must not reuse that public-read behavior for verified evidence or review media.
