# Immutable Release Manifest Policy

The checked-in `RELEASE_MANIFEST.json` is a candidate placeholder and remains
`PRODUCTION_PENDING`. It is not evidence of a deployable production artifact.

A release pipeline must populate, from its own immutable outputs:

- every image repository, immutable tag, image digest, and base-image digest;
- Python/Node/.NET dependency manifest hashes and compose/config hashes;
- model ID, immutable revision, checkpoint SHA-256, tokenizer/processor version;
- taxonomy, prompt/schema, and embedding versions;
- exact Git commit, SBOM reference, license manifest, and approvals.

`traffic-tracking validate-release-manifest --strict` rejects missing hashes, null
digests, mutable `latest`, unpinned model revisions, and a non-release status. Candidate
validation reports `PRODUCTION_PENDING` and never fills missing values. No production tag
or model promotion may be created from the checked-in candidate manifest.
