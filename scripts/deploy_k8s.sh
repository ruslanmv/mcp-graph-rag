#!/usr/bin/env bash
set -euo pipefail
NAMESPACE="${1:-graph-rag}"
helm upgrade --install graph-rag ./infra/helm --namespace "$NAMESPACE" --create-namespace
