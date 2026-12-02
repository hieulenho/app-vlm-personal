# CI Failure Triage

## Environment setup

Use Python 3.12 and Node.js 20 or newer. CI installs the tracking package with the semantic extra and the inference requirements:

```powershell
python -m pip install -e 'packages/tracking[semantic]' -r services/inference-api/requirements.txt pytest
```

The .NET job installs .NET 9 through `actions/setup-dotnet`. Docker Compose validation needs Docker Desktop or a current Compose plugin, but does not pull images.

## Run one check at a time

```powershell
# From repository root
python -m compileall -q packages/tracking/src services/inference-api

# Tracking paths and benchmark fixtures are package-relative
Set-Location packages/tracking
$env:PYTHONPATH = "src;../../services/inference-api"
python -m pytest -q tests
Set-Location ../..

$env:PYTHONPATH = "$PWD/packages/tracking/src;$PWD/services/inference-api"
python -m unittest discover -s services/inference-api/tests -p 'test_*.py'
node services/inference-api/tests/test_capture_browser.cjs
dotnet build apps/web/ObjectDetection.sln --configuration Release
docker compose -f deploy/docker-compose.yml config --quiet
```

## Classify the failure

### Collection/import failure

Symptoms include `ModuleNotFoundError`, `ImportError`, or pytest failing before reporting tests. First verify the editable install and `PYTHONPATH`. Inference tests need both `packages/tracking/src` and `services/inference-api`; the package suite must run from `packages/tracking` so its relative configs and fixtures resolve.

### Dependency/version conflict

Check `python -m pip show <package>` and compare with `packages/tracking/pyproject.toml` and `services/inference-api/requirements.txt`. Reinstall the declared package extras. Do not solve a conflict by broad skips or by silently using an unrelated global environment.

### Production logic or test logic failure

Run the smallest failing test with `-vv -s`, inspect the imported implementation, and reproduce with its fixture. Keep the expected behavior unchanged unless the specification itself is corrected and documented. A failure that survives with all declared dependencies and fixtures is a code/test defect, not an environment blocker.

### Missing checkpoint, dataset, or large artifact

Unit and contract tests in this repository use deterministic small fixtures and must not download model weights. A missing large dataset belongs to an explicit integration/benchmark command. Record the required path and provisioning step; do not add `skip`, `xfail`, or a broad “file exists” bypass to make CI green.

### GPU/CUDA failure

Check `nvidia-smi`, Docker GPU support, `torch.cuda.is_available()`, and the configured device. Unit tests should use CPU-safe deterministic paths. GPU model smoke tests require provisioned weights and a compatible CUDA runtime; report those as integration blockers rather than changing unit expectations.

### Filesystem/network failure

Check free disk space, permissions, Docker Desktop status, and whether a command is trying to reach Hugging Face or Docker Hub. CI unit jobs should not require external model downloads. Preserve the error and retry only after fixing the underlying environment.

### GitHub Actions/workflow failure

Inspect the job name and command in the workflow. Re-run the exact command locally from the same working directory. For dependency failures, compare the setup step with the package manifests. For path failures, check the job `working-directory` and `PYTHONPATH`; relative benchmark/config paths are intentionally package-root relative.

### Host-only tool blocker

If `dotnet` is unavailable locally, record it as an environment blocker. Verify the source with the same `.NET 9 SDK` container used by the Docker frontend build, or let the GitHub `dotnet` job provide the canonical host-independent check. Do not claim a host build passed when the SDK was absent.

## Collecting evidence

Save the exact command, working directory, exit code, relevant traceback, Python/Node/.NET/Docker versions, and environment variables such as `PYTHONPATH` (excluding credentials). For Docker, collect `docker compose config`, `docker compose ps`, and service logs with a bounded `--tail`; never commit logs, caches, model weights, videos, datasets, or secrets.
