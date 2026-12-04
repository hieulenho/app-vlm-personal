#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
WITH_QWEN=0
CHECK_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --with-qwen) WITH_QWEN=1 ;;
    --check-only) CHECK_ONLY=1 ;;
    *) printf 'Unknown option: %s\n' "$arg" >&2; exit 2 ;;
  esac
done
command -v docker >/dev/null || { echo 'Docker Desktop/Docker CLI is required.' >&2; exit 3; }
docker info >/dev/null
[ -f .env.local ] || cp .env.local.example .env.local
compose=(docker compose --env-file .env.local -f deploy/docker-compose.local.yml)
if [ "$CHECK_ONLY" -eq 1 ]; then "${compose[@]}" config --quiet; exit $?; fi
if [ "$WITH_QWEN" -eq 1 ]; then compose+=(--profile qwen); fi
"${compose[@]}" up -d --build
port="${INFERENCE_PORT:-8000}"
web_port="${WEB_PORT:-18080}"
for _ in $(seq 1 100); do
  if curl -fsS "http://127.0.0.1:${port}/api/v1/ready" >/tmp/app-vlm-local-ready.json; then
    status=$(python -c 'import json,sys; print(json.load(open(sys.argv[1])).get("status", ""))' /tmp/app-vlm-local-ready.json)
    case "$status" in ready|degraded) echo "Gateway readiness: $status"; echo "Local demo URL: http://127.0.0.1:${web_port}"; exit 0;; esac
  fi
  sleep 3
done
echo 'Gateway did not become ready; inspect compose logs.' >&2
exit 1
