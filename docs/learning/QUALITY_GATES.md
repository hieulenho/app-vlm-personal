# Quality Gates

Quality gates cover missing labels/provenance, evidence validity/retention, hashes, duplicates, conflicts, taxonomy, class balance, source leakage, annotation review, license, and media references. Any failure blocks a normal snapshot. `--force-research` can create a research-only report but cannot authorize promotion.

No quality gate treats model confidence as human review. Missing reviewed data returns `DATA_REQUIRED`.
