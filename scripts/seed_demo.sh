#!/usr/bin/env bash
set -euo pipefail

# Seed demo: ingest documents and run a few example calls against services.
# Requires services up (Neo4j, Qdrant, MinIO, Knowledge, Writer, Review).

ROOT_DIR=$(cd "$(dirname "$0")/.." && pwd)
DATA_DIR="$ROOT_DIR/datasets/sample_docs"

export INGEST_DIR="$DATA_DIR"

echo "[1/4] Ingestion…"
python -m apps.ingestion.run_once --inputs "$DATA_DIR" --persist-graph --persist-vectors || {
  echo "Ingestion failed"; exit 1; }

KNOW="${KNOWLEDGE_URL:-http://localhost:8001}"
WRIT="${WRITER_URL:-http://localhost:8002}"
REVW="${REVIEW_URL:-http://localhost:8003}"

echo "[2/4] Search hybrid…"
curl -sS -X POST "$KNOW/search_hybrid" \
  -H 'Content-Type: application/json' \
  -d '{"query":"obblighi dell\u2019operatore","k":5}' | jq .

echo "[3/4] Redline…"
BASE_FILE="$DATA_DIR/italian_norm_sample1.txt"
AMND_FILE="$DATA_DIR/italian_norm_sample2.txt"
BASE=$(jq -Rs . < "$BASE_FILE")
AMND=$(jq -Rs . < "$AMND_FILE")
curl -sS -X POST "$WRIT/make_redline" -H 'Content-Type: application/json' \
  -d "{\"base_text\":$BASE,\"amend_text\":$AMND,\"mode\":\"semantic\"}" | jq .

echo "[4/4] Policy validation…"
ANS_HTML="<p>Risposta di esempio con due citazioni.</p>"
CITS='[{"anchor":"art3"},{"anchor":"art4"}]'
curl -sS -X POST "$REVW/validate_policy" -H 'Content-Type: application/json' \
  -d "{\"answer\":$ANS_HTML,\"citations\":$CITS,\"pii_mode\":\"standard\"}" | jq .

echo "Done."
