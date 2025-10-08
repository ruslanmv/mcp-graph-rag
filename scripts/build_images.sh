#!/usr/bin/env bash
set -euo pipefail
REPO="${1:-yourrepo}"
TAG="${2:-latest}"

SERVICES=(knowledge writer review orchestrator bff)

for S in "${SERVICES[@]}"; do
  echo ">>> Building $S"
  docker build -f "apps/mcp_${S/knowledge/knowledge}/Dockerfile" -t "$REPO/$S:$TAG" .
done
