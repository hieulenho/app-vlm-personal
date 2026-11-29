# Development laptop setup

The repo intentionally excludes virtual environments, model weights, datasets and runtime outputs. Create a Python 3.12 environment, install `packages/tracking` plus `services/inference-api` requirements, provision models under ignored `models/`, then start the personal Compose dev stack. Install the .NET 9 SDK before building `apps/web/ObjectDetection.sln`.

Validate with the Python regression suites, tracking pytest suite, browser capture test, Docker Compose config validation and a short extended-display smoke test before publishing images.
