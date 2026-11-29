# Docker and release

Personal images use the `hieulenho/app-vlm-*` namespace and must never overwrite the existing `hieulenho/vlm-*` customer images. Build from the repository root after all tests pass, tag with an immutable date/version tag plus `latest`, smoke-test a fresh pull, then push. GitHub source publishing is gated on a clean public-repo audit: no secrets, nested gitlinks, model weights, videos or files over 10 MB.
