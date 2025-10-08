from __future__ import annotations
from typing import Any, Dict, List, Optional

from libs.common.schemas import Chunk, Locator
from libs.clients import vector_client as vdb  # module-level API expected by repo
from .ingest_tools import valid_as_of, payload_to_chunk, build_anchors


def _lexical_score(text: str, query: str) -> float:
    if not text or not query:
        return 0.0
    q = query.lower().split()
    t = set(text.lower().split())
    return sum(1.0 for w in q if w in t) / max(1, len(q))


def search_hybrid(q: str, as_of: Optional[str] = None, k: int = 15, alpha: float = 0.7) -> Dict[str, Any]:
    """
    1) Vector search (Qdrant) via existing module-level API
    2) Add lexical score
    3) Merge: score = alpha*vector + (1-alpha)*lexical
    4) Filter by temporal 'as_of' if payload carries valid_from/valid_to
    Returns dict with chunks & anchors ready for response marshalling.
    """
    # Call existing helper from libs.clients.vector_client
    results: List[Dict[str, Any]] = vdb.search_hybrid(q, filters=None, k=max(k * 3, 10))  # fetch extra

    # score merge + temporal filtering
    merged: List[Dict[str, Any]] = []
    for p in results:
        v_score = float(p.get("score", p.get("score_vec", 0.0)))
        l_score = _lexical_score(p.get("text", ""), q)
        p["score"] = alpha * v_score + (1 - alpha) * l_score
        if valid_as_of(p.get("valid_from"), p.get("valid_to"), as_of):
            merged.append(p)

    merged.sort(key=lambda x: x.get("score", 0.0), reverse=True)
    top = merged[:k]

    chunks: List[Chunk] = [payload_to_chunk(p) for p in top]
    anchors: List[Locator] = build_anchors(chunks)
    return {"chunks": chunks, "anchors": anchors}
