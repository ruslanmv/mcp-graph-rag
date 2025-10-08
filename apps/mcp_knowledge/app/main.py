from __future__ import annotations
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

from libs.common.schemas import Chunk, Locator, Node, Edge
from libs.clients import vector_client as vdb
from libs.clients import graph_client as gdb

app = FastAPI(title="Knowledge MCP", version="0.1.0")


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
    results = vdb.search_hybrid(req.query, req.filters, req.k)
    chunks: List[Chunk] = []
    anchors: List[Locator] = []
    for p in results:
        chunks.append(
            Chunk(
                chunk_id=p.get("chunk_id"),
                source_id=p.get("source_id"),
                article=p.get("article"),
                clause=p.get("clause"),
                text=p.get("text", ""),
                score=p.get("score", 0.0),
                locators=[Locator(anchor=p.get("article"), url=None)],
            )
        )
        anchors.append(Locator(anchor=p.get("article")))
    return SearchResponse(chunks=chunks, anchors=anchors)


@app.post("/expand_graph", response_model=ExpandResponse)
def expand_graph(req: ExpandRequest):
    g = gdb.expand_graph(req.anchors, req.as_of_date, req.hops)
    nodes = [Node(**n) for n in g.get("nodes", [])]
    edges = [Edge(**e) for e in g.get("edges", [])]
    return ExpandResponse(nodes=nodes, edges=edges, lineage=g.get("lineage", {}))


@app.get("/get_lineage")
def get_lineage(node_id: str, as_of_date: Optional[str] = None):
    return gdb.get_lineage(node_id, as_of_date)
