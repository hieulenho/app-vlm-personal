#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v docker >/dev/null || { echo 'Docker CLI is required.' >&2; exit 3; }
args=(--env-file .env.local -f deploy/docker-compose.local.yml down)
[ "${1:-}" = '--volumes' ] && args+=(--volumes)
docker compose "${args[@]}"
