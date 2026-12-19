#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKSPACE_DIR="$(cd "${ROOT_DIR}/.." && pwd)"
OUT_DIR="${ROOT_DIR}/bin"

echo "==> Preparing output directory: ${OUT_DIR}"
mkdir -p "${OUT_DIR}"

echo "==> Building ikuai-tools-service (linux/amd64 & linux/arm64)"
(
  cd "${WORKSPACE_DIR}/ikuai-tools-service"
  CGO_ENABLED=0 GOOS=linux GOARCH=amd64 GOWORK=off go build -trimpath -ldflags="-s -w" -o "${OUT_DIR}/ikuai-tools-service-linux-amd64" ./cmd/server
  CGO_ENABLED=0 GOOS=linux GOARCH=arm64 GOWORK=off go build -trimpath -ldflags="-s -w" -o "${OUT_DIR}/ikuai-tools-service-linux-arm64" ./cmd/server
)

echo "==> Building ikuai-agent (linux/amd64 & linux/arm64)"
(
  cd "${WORKSPACE_DIR}/ikuai-agent"
  CGO_ENABLED=0 GOOS=linux GOARCH=amd64 GOWORK=off go build -trimpath -ldflags="-s -w" -o "${OUT_DIR}/ikuai-agent-linux-amd64" ./cmd/agent
  CGO_ENABLED=0 GOOS=linux GOARCH=arm64 GOWORK=off go build -trimpath -ldflags="-s -w" -o "${OUT_DIR}/ikuai-agent-linux-arm64" ./cmd/agent
)

echo "==> Building ikuai-frontend (Vite production bundle)"
(
  cd "${WORKSPACE_DIR}/ikuai-frontend"
  if [[ ! -d node_modules ]]; then
    npm ci --registry=https://registry.npmmirror.com
  fi
  npm run build
)

if [[ "${1:-}" == "--docker" ]]; then
  echo "==> Building Docker images"
  docker build -f "${WORKSPACE_DIR}/ikuai-tools-service/Dockerfile" -t ikuai-tools-service:latest "${WORKSPACE_DIR}"
  docker build -f "${WORKSPACE_DIR}/ikuai-agent/Dockerfile" -t ikuai-agent:latest "${WORKSPACE_DIR}/ikuai-agent"
  docker build -t ikuai-frontend:latest "${WORKSPACE_DIR}/ikuai-frontend"
fi

echo "==> Build complete:"
ls -lh "${OUT_DIR}"
