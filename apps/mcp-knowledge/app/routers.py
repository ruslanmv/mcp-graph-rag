from __future__ import annotations
from typing import Any, Dict, List, Optional

from fastapi import APIRouter

from libs.common.schemas import Chunk, Locator, Node, Edge
from .service import retrieval as svc_retrieval
from .service import graph as svc_graph

router = APIRouter()


@router.post("/search_hybrid", response_model=dict)
def search_hybrid(payload: Dict[str, Any]):
    q: str = payload.get("query", "")
    as_of: Optional[str] = payload.get("as_of_date")
    k: int = int(payload.get("k", 15))
    out = svc_retrieval.search_hybrid(q=q, as_of=as_of, k=k)
    # Pydantic models are JSON serializable; return as dict
    return {"chunks": [c.dict() for c in out["chunks"]], "anchors": [a.dict() for a in out["anchors"]]}


@router.post("/expand_graph", response_model=dict)
def expand_graph(payload: Dict[str, Any]):
    seeds: List[str] = payload.get("anchors", [])
    hops: int = int(payload.get("hops", 1))
    as_of: Optional[str] = payload.get("as_of_date")
    g = svc_graph.expand_graph(seeds, hop=hops, as_of=as_of)
    return g


@router.get("/lineage", response_model=dict)
def lineage(node_id: str, as_of_date: Optional[str] = None):
    return svc_graph.get_lineage(node_id=node_id, as_of=as_of_date)
