#!/usr/bin/env bash
set -euo pipefail
docker compose -f infra/docker/docker-compose.yml up --build -d
echo "Stack is starting. Use scripts/seed_demo.sh to load sample data."
