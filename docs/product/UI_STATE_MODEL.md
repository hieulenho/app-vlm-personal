# UI State Model

The live UI distinguishes `pending` (processing), `candidate` (needs review), `verified` (explicitly reviewed), `rejected`, `unknown`, `stale`, and `error`. Candidate is never rendered as verified. Legacy `semantic_status` and `accepted` remain for compatibility, with only verified mapping to accepted.

Rows retain canonical ID/generation, confidence/uncertainty, evidence refs, decision action/reasons, and provenance when present. Canonical identity continuity survives raw tracker-ID changes; session reset clears session-local state without deleting persistent memory. Degraded review/storage displays an unavailable/retry state and never removes live tracks.
