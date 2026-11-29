#!/usr/bin/env bash
set -Eeuo pipefail

LAN=0
PORT=18080
INSTALL_DIR="${HOME}/.local/share/objectdetection-vlm"
CAPTURE_DEVICE=/dev/video0
COMPOSE_FILE=compose.jetson.yml
while [[ $# -gt 0 ]]; do
  case "$1" in
    --lan) LAN=1; shift ;;
    --port) PORT="$2"; shift 2 ;;
    --install-dir) INSTALL_DIR="$2"; shift 2 ;;
    --capture-device) CAPTURE_DEVICE="$2"; shift 2 ;;
    --pc) COMPOSE_FILE=compose.windows.yml; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

command -v docker >/dev/null || { echo 'Docker CLI is required.' >&2; exit 1; }
docker info >/dev/null || { echo 'Docker daemon is not running.' >&2; exit 1; }
mkdir -p "$INSTALL_DIR/models/yolo" "$INSTALL_DIR/models/hub"
cp "$(dirname "$0")/$COMPOSE_FILE" "$INSTALL_DIR/compose.yml"
if [[ ! -f "$INSTALL_DIR/.env" ]]; then cp "$(dirname "$0")/../.env.example" "$INSTALL_DIR/.env"; fi

sed -i -E "s|^VLM_PORT=.*|VLM_PORT=$PORT|" "$INSTALL_DIR/.env"
if [[ "$LAN" == 1 ]]; then sed -i -E 's|^VLM_BIND_ADDRESS=.*|VLM_BIND_ADDRESS=0.0.0.0|' "$INSTALL_DIR/.env"; else sed -i -E 's|^VLM_BIND_ADDRESS=.*|VLM_BIND_ADDRESS=127.0.0.1|' "$INSTALL_DIR/.env"; fi
sed -i -E "s|^CAPTURE_DEVICE=.*|CAPTURE_DEVICE=$CAPTURE_DEVICE|" "$INSTALL_DIR/.env" || true

if [[ "$COMPOSE_FILE" == compose.jetson.yml ]]; then
  export YOLO_MODELS_DIR="$INSTALL_DIR/models/yolo"
  export VLM_MODEL_CACHE="$INSTALL_DIR/models/hub"
  export CAPTURE_DEVICE
fi
cd "$INSTALL_DIR"
docker compose --env-file .env -f compose.yml pull
docker compose --env-file .env -f compose.yml up -d
echo "ObjectDetection VLM is running at http://localhost:$PORT"
if [[ "$LAN" == 1 ]]; then echo "LAN mode enabled: open http://<IP-of-this-machine>:$PORT from Laptop A"; fi
echo "Install directory: $INSTALL_DIR"
