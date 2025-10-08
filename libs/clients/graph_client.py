from __future__ import annotations
import logging
import os
from typing import Any, Dict, Iterable, List

from neo4j import GraphDatabase

logger = logging.getLogger(__name__)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

# Mapping from logical types to Neo4j labels
NODE_LABELS = {
    "NORMA": "Norma",
    "CONTRATTO": "Contratto",
    "ARTICOLO": "Articolo",
    "COMMA": "Comma",
    "CLAUSOLA": "Clausola",
}

REL_TYPES = {"CONTAINS", "ABROGA", "MODIFICA", "CITA", "IMPATTA_SU"}


class GraphClient:
    def __init__(self, uri: str | None = None, user: str | None = None, password: str | None = None):
        self._driver = GraphDatabase.driver(uri or NEO4J_URI, auth=(user or NEO4J_USER, password or NEO4J_PASSWORD))

    def close(self) -> None:
        try:
            self._driver.close()
        except Exception:  # pragma: no cover
            pass

    def ensure_indexes(self) -> None:
        cy = [
            "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Base) REQUIRE n.node_id IS UNIQUE",
            "CREATE INDEX IF NOT EXISTS FOR (n:Norma) ON (n.title)",
            "CREATE INDEX IF NOT EXISTS FOR (n:Articolo) ON (n.articolo)",
            "CREATE INDEX IF NOT EXISTS FOR (n:Clausola) ON (n.clausola)",
        ]
        with self._driver.session() as s:
            for stmt in cy:
                s.run(stmt).consume()
        logger.info("Neo4j indexes ensured")

    @staticmethod
    def _labels_for(node_type: str) -> List[str]:
        label = NODE_LABELS.get(node_type.upper(), "Base")
        return ["Base", label]

    def upsert_nodes(self, nodes: List[Dict[str, Any]]) -> None:
        if not nodes:
            return
        cy = (
            "UNWIND $rows AS n "
            "MERGE (x:Base {node_id: n.id}) "
            "SET x += n.props "
            "WITH x, n "
            "CALL apoc.create.addLabels(x, $labels) YIELD node "
            "RETURN count(node) AS c"
        )
        rows = [{"id": n["id"], "props": n.get("props", {}), "type": n.get("type", "Base")} for n in nodes]
        # labels are per‑row; send once per tx using the first row type if same; otherwise fall back to per‑row apoc
        # Here we pass a single set of labels; APOC will add duplicates harmlessly
        with self._driver.session() as s:
            for n in nodes:
                s.run(
                    cy,
                    rows=[{"id": n["id"], "props": n.get("props", {})}],
                    labels=self._labels_for(n.get("type", "Base")),
                ).consume()
        logger.debug("Upserted %d nodes", len(nodes))

    def upsert_rels(self, rels: List[Dict[str, Any]]) -> None:
        if not rels:
            return
        # Validate rel types early
        for r in rels:
            if r.get("type") not in REL_TYPES:
                raise ValueError(f"Unsupported relationship type: {r}")
        cy = (
            "UNWIND $rows AS r "
            "MATCH (a:Base {node_id: r.start_id}), (b:Base {node_id: r.end_id}) "
            "CALL apoc.merge.relationship(a, r.type, {}, r.props, b, {}) YIELD rel "
            "RETURN count(rel) AS c"
        )
        rows = [{"start_id": r["start_id"], "end_id": r["end_id"], "type": r["type"], "props": r.get("props", {})} for r in rels]
        with self._driver.session() as s:
            s.run(cy, rows=rows).consume()
        logger.debug("Upserted %d relationships", len(rels))
