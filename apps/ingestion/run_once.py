from __future__ import annotations
import argparse
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

from apps.ingestion.parsing import parse_document
from apps.ingestion.chunking import split_into_units
from apps.ingestion.ner_re import extract_entities_relations
from libs.clients.storage_client import Storage
from libs.clients.vector_client import VectorClient
from libs.clients.graph_client import GraphClient


logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("ingestion")


@dataclass
class CLI:
    inputs_dir: str
    persist_graph: bool
    persist_vectors: bool
    uploads_bucket: str


def iter_files(root: Path) -> Iterable[Path]:
    exts = {".txt", ".md", ".pdf", ".docx"}
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in exts:
            yield p


def build_vector_points(units: List[Dict[str, Any]], meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    points: List[Dict[str, Any]] = []
    for u in units:
        payload = {
            "unit_id": u["unit_id"],
            "source_id": meta["doc_id"],
            "doc_type": meta.get("doc_type"),
            "unit_type": u.get("unit_type"),
            "articolo": u.get("articolo"),
            "comma": u.get("comma"),
            "clausola": u.get("clausola"),
            "valid_from": u.get("valid_from"),
            "valid_to": u.get("valid_to"),
            "text": u.get("text", ""),
        }
        points.append({"id": u["unit_id"], "text": u.get("text", ""), "payload": payload})
    return points


def run(inputs_dir: str, persist_graph: bool, persist_vectors: bool) -> None:
    """End‑to‑end ingestion: parse → chunk → NER/RE → persist graph & vectors → store originals.

    Args:
        inputs_dir: Directory with input documents (pdf, docx, txt, md).
        persist_graph: If True, write nodes/edges to Neo4j.
        persist_vectors: If True, write embeddings to Qdrant.
    """
    root = Path(inputs_dir)
    if not root.exists():
        raise FileNotFoundError(f"Input directory not found: {root}")

    storage = Storage()
    vclient = VectorClient()
    gclient = GraphClient()
    gclient.ensure_indexes()

    files = list(iter_files(root))
    if not files:
        logger.warning("No ingestible files found under %s", root)
        return

    logger.info("Found %d files to ingest", len(files))

    for path in files:
        try:
            raw = path.read_bytes()
            # store original first for traceability
            s3_key = f"uploads/{path.name}"
            s3_uri = storage.put_bytes(s3_key, raw, content_type="application/octet-stream")

            meta, text = parse_document(raw, filename=path.name)
            meta["source_uri"] = s3_uri
            units = split_into_units(text, meta)
            ents, rels = extract_entities_relations(units, meta)

            if persist_vectors:
                points = build_vector_points(units, meta)
                vclient.ensure_collection()
                vclient.upsert(points)
                logger.info("Upserted %d vector points for %s", len(points), meta["doc_id"])

            if persist_graph:
                # also create CONTAINS edges from doc to units
                contains_edges = [
                    {"type": "CONTAINS", "start_id": meta["doc_id"], "end_id": u["unit_id"], "props": {}}
                    for u in units
                ]
                gclient.upsert_nodes(ents)
                gclient.upsert_rels(contains_edges + rels)
                logger.info(
                    "Upserted %d nodes and %d rels for %s",
                    len(ents), len(contains_edges) + len(rels), meta["doc_id"],
                )
        except Exception as e:
            logger.exception("Failed to ingest %s: %s", path, e)

    gclient.close()
    logger.info("Ingestion completed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Graph‑RAG Ingestion Runner")
    parser.add_argument("--inputs", dest="inputs_dir", default=os.getenv("INGEST_DIR", "datasets/sample_docs"))
    parser.add_argument("--persist-graph", action="store_true")
    parser.add_argument("--persist-vectors", action="store_true")
    args = parser.parse_args()

    run(args.inputs_dir, args.persist_graph, args.persist_vectors)


if __name__ == "__main__":
    main()
