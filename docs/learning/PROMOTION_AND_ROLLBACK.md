# Promotion and Rollback

Promotion requires a passing non-synthetic evaluation, no metric/class/unknown/resource regression, approved license, explicit human approval, and an existing rollback artifact. `DATA_REQUIRED`, `TRAINING_BACKEND_PENDING`, synthetic fixtures, missing evidence, hash mismatch, or missing rollback target block production.

Rollback is a dry-run-capable pointer transition. It verifies the target and compatibility, records actor/reason/evidence, does not delete artifacts, and never silently changes realtime configuration. A local registry rollback is not a production deployment.
