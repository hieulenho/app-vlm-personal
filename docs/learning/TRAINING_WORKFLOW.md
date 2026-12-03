# Offline Training Workflow

The workflow is `verified curation -> quality/leakage gate -> immutable snapshot -> dry-run/backend validation -> training -> evaluation -> registry`. The current implementation provides the contract and dry-run backend; a real training backend is `TRAINING_BACKEND_PENDING` and no weights are loaded or produced by CI or realtime services.

Every run records dataset snapshot, base-model hash, code/config hashes, seed, environment/framework versions, hardware, status, metrics, artifact references, and failure reason. A training run never promotes itself.
