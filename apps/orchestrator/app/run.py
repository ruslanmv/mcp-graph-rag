from __future__ import annotations
import os
import json
import logging
from typing import Dict, Any, Iterable
import requests
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

KNOWLEDGE_URL = os.getenv("KNOWLEDGE_URL", "http://knowledge:8000")
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))

log = logging.getLogger(__name__)
app = FastAPI(title="Orchestrator", version="0.1.0")


def _post(url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    r = requests.post(url, json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def build_context_bundle(query: str, as_of_date: str | None = None, k: int = 8) -> Dict[str, Any]:
    sr = _post(f"{KNOWLEDGE_URL}/search_hybrid", {"query": query, "k": k})
    anchor_ids = [a.get("anchor") for a in sr.get("anchors", []) if a]
    gr = _post(f"{KNOWLEDGE_URL}/expand_graph", {"anchors": anchor_ids, "as_of_date": as_of_date, "hops": 2})
    return {
        "chunks": sr.get("chunks", []),
        "anchors": sr.get("anchors", []),
        "nodes": gr.get("nodes", []),
        "edges": gr.get("edges", []),
        "lineage": gr.get("lineage", {}),
        "as_of_date": as_of_date,
    }


@app.post("/chat")
def chat(payload: Dict[str, Any]):
    query = payload.get("query", "").strip()
    as_of_date = payload.get("as_of_date")

    def stream() -> Iterable[bytes]:
        yield json.dumps({"event": "started"}).encode() + b"\n"
        try:
            bundle = build_context_bundle(query, as_of_date)
            # naïve stitched answer from top chunks
            answer = " ".join(ch.get("text", "") for ch in bundle.get("chunks", [])[:3])
            out = {
                "answer": answer or "Nessun risultato.",
                "citations": bundle.get("anchors", []),
                "context": {"nodes": bundle.get("nodes", []), "edges": bundle.get("edges", [])},
            }
            yield json.dumps({"event": "partial", "data": out}).encode() + b"\n"
            yield json.dumps({"event": "completed"}).encode() + b"\n"
        except Exception as e:
            log.exception("chat error")
            yield json.dumps({"event": "error", "error": str(e)}).encode() + b"\n"
    return StreamingResponse(stream(), media_type="application/jsonl")
