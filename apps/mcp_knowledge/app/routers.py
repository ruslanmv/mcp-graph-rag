from __future__ import annotations
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from libs.common.schemas import Chunk, Locator, Node, Edge
from .service.retrieval import hybrid_search
from .service.graph import expand_small_subgraph
from libs.util.logging import setup_json_logging, instrument_fastapi

setup_json_logging()
app = FastAPI(title="Knowledge MCP", version="0.2.0")
instrument_fastapi(app)

class SearchRequest(BaseModel):
    query: str
    filters: Dict[str, Any] = {}
    k: int = 8
class SearchResponse(BaseModel):
    chunks: List[Chunk]
    anchors: List[Locator]
class ExpandRequest(BaseModel):
    anchors: List[str]
    as_of_date: Optional[str] = None
    hops: int = 2
class ExpandResponse(BaseModel):
    nodes: List[Node]
    edges: List[Edge]
    lineage: Dict[str, str] = {}

@app.post("/search_hybrid", response_model=SearchResponse)
def search_hybrid(req: SearchRequest):
    chunks, anchors = hybrid_search(req.query, k=req.k, filters=req.filters)
    return SearchResponse(chunks=[Chunk(**c) for c in chunks], anchors=[Locator(**a) for a in anchors])

@app.post("/expand_graph", response_model=ExpandResponse)
def expand_graph(req: ExpandRequest):
    out = expand_small_subgraph(req.anchors, as_of_date=req.as_of_date, hops=req.hops)
    return ExpandResponse(nodes=[Node(**n) for n in out.get("nodes", [])],
                          edges=[Edge(**e) for e in out.get("edges", [])],
                          lineage=out.get("lineage", {}))

@app.get("/health")
def health():
    return {"ok": True}
