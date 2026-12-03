# Dataset Snapshots

A `dataset_snapshot.v1` is immutable metadata: manifest, quality report, leakage report, source/content hashes, split policy, taxonomy, annotation version, creation commit, license, and deterministic hashes. Existing output is never overwritten unless an explicit offline overwrite flag is supplied.

Splits are group-aware. The same video, camera, session, persistent object, observation, or configured track group must not cross train/validation/test. Near-duplicate and content-hash violations fail the snapshot. Synthetic fixtures are plumbing tests only.
