from __future__ import annotations
import os
from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")


def _driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def _temporal_predicate(as_of: Optional[str]) -> str:
    if not as_of:
        return "true"
    # valid_from <= as_of < valid_to (or open‑ended)
    return (
        "(coalesce(r.valid_from,'0000-01-01') <= $as_of) "
        "AND (r.valid_to IS NULL OR $as_of < r.valid_to)"
    )


def expand_graph(seed_ids: List[str], hop: int = 1, as_of: Optional[str] = None) -> Dict[str, Any]:
    """Return neighborhood subgraph (nodes + edges) around seeds, filtered by temporal validity when provided."""
    if not seed_ids:
        return {"nodes": [], "edges": [], "lineage": {}}

    cypher = f"""
    MATCH (n:Base) WHERE n.node_id IN $ids
    CALL apoc.path.subgraphAll(n, {{maxLevel:$hop}}) YIELD nodes, relationships
    WITH nodes, [r IN relationships WHERE {_temporal_predicate(as_of)}] AS rels
    WITH [x IN nodes | {{node_id:x.node_id, type:last(labels(x)), title:x.title, date_effective:x.date_effective}}] AS nodes,
         [r IN rels | {{src:startNode(r).node_id, rel:type(r), dst:endNode(r).node_id, valid_from:r.valid_from, valid_to:r.valid_to}}] AS edges
    RETURN nodes, edges
    """

    with _driver() as d, d.session() as s:
        rec = s.run(cypher, ids=seed_ids, hop=int(hop), as_of=as_of).single()
        nodes = rec["nodes"] if rec else []
        edges = rec["edges"] if rec else []
    return {"nodes": nodes, "edges": edges, "lineage": {}}


def get_lineage(node_id: str, as_of: Optional[str] = None) -> Dict[str, Any]:
    """Return upstream/downstream lineage via MODIFICA/ABROGA edges, optionally filtered by as‑of."""
    rel_pred = _temporal_predicate(as_of)
    cypher = f"""
    MATCH (n:Base {{node_id:$id}})
    OPTIONAL MATCH pathUp = (u:Base)-[rUp:MODIFICA|ABROGA*1..5]->(n)
      WHERE all(r IN relationships(pathUp) WHERE {rel_pred})
    WITH n, collect(DISTINCT u.node_id) AS upstream
    OPTIONAL MATCH pathDn = (n)-[rDn:MODIFICA|ABROGA*1..5]->(d:Base)
      WHERE all(r IN relationships(pathDn) WHERE {rel_pred})
    RETURN upstream, collect(DISTINCT d.node_id) AS downstream
    """
    with _driver() as d, d.session() as s:
        rec = s.run(cypher, id=node_id, as_of=as_of).single()
        if not rec:
            return {"upstream": [], "downstream": []}
        return {"upstream": rec.get("upstream", []), "downstream": rec.get("downstream", [])}
