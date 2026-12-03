# Secrets and Access

Inject `VLM_API_KEY`, `VLM_REVIEW_TOKEN`, `VLM_INTERNAL_TOKEN`, JWT signing keys, MySQL/MinIO/Qdrant credentials, and camera credentials through a protected secret mechanism. Do not commit real `.env`, print values, or include them in backups/logs. Rotate tokens through staged replacement and bounded restart; preserve correlation/audit evidence.

Review/export/registry/promotion/rollback/destructive operations require role authorization. Private workers remain on internal networks. Local development may use an explicitly named permissive profile; release defaults fail closed. Legacy .NET controllers and public-read catalog media require a separate migration plan and are not trusted for Phase 6 evidence.
