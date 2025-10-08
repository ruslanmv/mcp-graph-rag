from __future__ import annotations
import os
import requests

BASES = {
    "knowledge": os.getenv("KNOWLEDGE_URL", "http://knowledge:8000"),
    "writer": os.getenv("WRITER_URL", "http://writer:8000"),
    "review": os.getenv("REVIEW_URL", "http://review:8000"),
}
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))


def call_mcp(service: str, endpoint: str, payload: dict):
    url = f"{BASES[service]}/{endpoint}"
    r = requests.post(url, json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


# Convenience wrappers
search_hybrid = lambda q, f=None, k=8: call_mcp("knowledge", "search_hybrid", {"query": q, "filters": f or {}, "k": k})
expand_graph = lambda a, d=None, h=2: call_mcp("knowledge", "expand_graph", {"anchors": a, "as_of_date": d, "hops": h})
draft_answer = lambda ctx, style="concise", audience="legal": call_mcp("writer", "draft_answer", {"context_chunks": ctx["chunks"], "subgraph": {"nodes": ctx.get("nodes", []), "edges": ctx.get("edges", [])}, "style": style, "audience": audience})
make_redline = lambda base_id, amend_id, mode="semantic": call_mcp("writer", "make_redline", {"base_doc_id": base_id, "amendment_doc_id": amend_id, "mode": mode})
validate_policy = lambda ans, cites: call_mcp("review", "validate_policy", {"answer": ans, "citations": cites})
open_review = lambda payload, reviewers=None, sla=None: call_mcp("review", "open_review", {"payload": payload, "reviewers": reviewers or [], "sla": sla})
commit_decision = lambda rid, decision, notes=None: call_mcp("review", "commit_decision", {"review_id": rid, "decision": decision, "notes": notes})
