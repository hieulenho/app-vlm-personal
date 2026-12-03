# Retrieval Benchmark

The retrieval benchmark is deterministic and reports plumbing safety metrics, including verified-only leakage and bounded-context violations. Synthetic fixtures are explicitly marked and are not production accuracy evidence.

Without a reviewed multi-session corpus, identity ground truth, and embedding manifest, the command returns `DATA_REQUIRED` with exit code `3`. This is an expected state, not a failed accuracy claim. Similarity scores remain hints and never become verified identity or ground truth.
