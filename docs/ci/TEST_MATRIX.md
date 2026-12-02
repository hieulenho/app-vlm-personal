# CI Test Matrix

All commands assume the repository root unless a working directory is shown. Python jobs use Python 3.12. The tracking suite must run from `packages/tracking` because benchmark/config paths are package-relative.

| CI job | Command | Working directory | Dependencies | GPU/models | Detects | Artifacts/reports |
|---|---|---|---|---|---|---|
| Python compile gate | `python -m compileall -q packages/tracking/src services/inference-api` | Repository root | Python 3.12 | No | Syntax and bytecode compilation errors | None | 
| Tracking package tests | `python -m pytest -q tests` | `packages/tracking` | `pip install -e 'packages/tracking[semantic]' -r services/inference-api/requirements.txt pytest` | No GPU; no model weights; deterministic fixtures included under `packages/tracking/tests/fixtures` | Tracking, identity, benchmark, schema, and utility regressions | Pytest stdout; temporary files under ignored `packages/tracking/outputs/pytest_tmp` | 
| Inference API tests | `python -m unittest discover -s services/inference-api/tests -p 'test_*.py'` with `PYTHONPATH=packages/tracking/src:services/inference-api` | Repository root | Same Python dependencies as tracking job | No | Gateway, capture, identity resolver, and API contract regressions | Unittest stdout | 
| Browser capture contract | `node services/inference-api/tests/test_capture_browser.cjs` | Repository root | Node.js 20+ | No | Inline JavaScript parsing, atomic painting, stale-session suppression, errors, and bitmap cleanup | Node stdout | 
| .NET Release build | `dotnet build apps/web/ObjectDetection.sln --configuration Release` | Repository root | .NET 9 SDK; CI uses `actions/setup-dotnet@v4` | No | C#, Razor, project restore, and Blazor publish compilation | Build stdout and compiler warnings | 
| Compose validation | `docker compose -f deploy/docker-compose.yml config --quiet` | Repository root | Docker Compose | No images/models required | YAML interpolation, service references, and Compose schema errors | Compose stdout | 

## Local commands

```powershell
$env:PYTHONPATH = "$PWD/packages/tracking/src;$PWD/services/inference-api"
python -m compileall -q packages/tracking/src services/inference-api
python -m pytest -q packages/tracking/tests       # run from repository root; pytest config finds package root
python -m unittest discover -s services/inference-api/tests -p 'test_*.py'
node services/inference-api/tests/test_capture_browser.cjs
dotnet build apps/web/ObjectDetection.sln --configuration Release
docker compose -f deploy/docker-compose.yml config --quiet
```

For a host without .NET SDK, use the repository frontend Docker build or an SDK container. Do not install model weights for unit/contract tests. Model/GPU smoke tests are separate integration checks and are not part of the unit job.
