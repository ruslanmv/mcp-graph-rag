from __future__ import annotations
import os
import uuid
from typing import Iterable, List, Optional

import requests
from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from anyio import to_thread

from libs.clients.storage_client import Storage

router = APIRouter()

ORCH_URL = os.getenv("ORCH_URL", os.getenv("ORCHESTRATOR_URL", "http://orchestrator:8010"))
KNOW_URL = os.getenv("KNOWLEDGE_URL", "http://mcp-knowledge:8001")
WRIT_URL = os.getenv("WRITER_URL", "http://mcp-writer:8002")
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))

store = Storage()


@router.post("/chat")
async def chat(req: Request):
    body = await req.json()
    r = requests.post(f"{ORCH_URL}/chat", json=body, timeout=TIMEOUT, stream=True)
    r.raise_for_status()

    def gen() -> Iterable[bytes]:
        for line in r.iter_lines():
            if line:
                yield line + b"\n"

    return StreamingResponse(gen(), media_type="application/jsonl")


@router.post("/upload")
async def upload(file: UploadFile = File(...)):
    key = f"uploads/{uuid.uuid4()}-{file.filename}"
    data = await file.read()
    await to_thread.run_sync(lambda: store.put_bytes(key, data, content_type=file.content_type or "application/octet-stream"))
    url = await to_thread.run_sync(lambda: store.presign_get(key))
    return {"key": key, "url": url}


# ---------- Emendamenti (Template 1 & 2) ----------

def _short(txt: Optional[str], n: int = 220) -> str:
    if not txt:
        return ""
    t = txt.strip().replace("\n", " ")
    return t[:n] + ("…" if len(t) > n else "")


@router.get("/emendamenti")
def list_emendamenti(q: str = Query("modifiche abrogazioni rimborso trasparenza"), as_of: Optional[str] = None, k: int = 20):
    """Return a grid of candidate amendment units from Knowledge /search_hybrid."""
    try:
        resp = requests.post(f"{KNOW_URL}/search_hybrid", json={"query": q, "k": k, "as_of_date": as_of}, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        items = []
        for ch in data.get("chunks", []):
            cid = ch.get("chunk_id") or ch.get("source_id")
            art = ch.get("article") or ch.get("clause")
            items.append({
                "id": cid,
                "title": f"{art or 'Unit'} — {ch.get('source_id')}",
                "subtitle": ch.get("clause") or ch.get("article"),
                "score": ch.get("score"),
                "source_id": ch.get("source_id"),
                "snippet": _short(ch.get("text")),
            })
        return {"items": items}
    except Exception as e:  # pragma: no cover
        raise HTTPException(502, f"Knowledge service error: {e}")


def _fetch_unit_text(unit_id: str) -> Optional[str]:
    # Filtered search by unit_id (payload key) – we pass unit_id as a query hint as well
    try:
        r = requests.post(
            f"{KNOW_URL}/search_hybrid",
            json={"query": unit_id, "k": 1, "filters": {"unit_id": unit_id}},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        chunks = r.json().get("chunks", [])
        if chunks:
            return chunks[0].get("text")
    except Exception:
        pass
    return None


@router.get("/emendamenti/{unit_id}")
def emendamento_detail(unit_id: str, as_of: Optional[str] = None):
    """Resolve neighborhood, infer base & amendment, make redline and export URLs."""
    try:
        g = requests.post(
            f"{KNOW_URL}/expand_graph",
            json={"anchors": [unit_id], "as_of_date": as_of, "hops": 1},
            timeout=TIMEOUT,
        ).json()
        edges: List[dict] = g.get("edges", [])
        base_id = None
        amend_id = None
        # Prefer MODIFICA over ABROGA for redlines
        for rtype in ("MODIFICA", "ABROGA"):
            for e in edges:
                if e.get("rel") == rtype:
                    # our ingestion sets start = modifying unit, end = target article
                    amend_id = e.get("src")
                    base_id = e.get("dst")
                    break
            if base_id and amend_id:
                break
        if not base_id:
            # fallback: use the provided unit as both
            base_id = unit_id
            amend_id = unit_id

        base_text = _fetch_unit_text(base_id) or ""
        amend_text = _fetch_unit_text(amend_id) or ""

        # Generate redline HTML then export (HTML + PDF)
        red = requests.post(f"{WRIT_URL}/make_redline", json={"base_text": base_text, "amend_text": amend_text, "mode": "semantic"}, timeout=TIMEOUT)
        red.raise_for_status()
        html = red.json().get("html", "")
        exp = requests.post(f"{WRIT_URL}/export", json={"output_html": html, "title": f"redline-{unit_id}", "format": "pdf"}, timeout=TIMEOUT)
        exp.raise_for_status()
        return {
            "id": unit_id,
            "title": f"Redline {unit_id}",
            "base_id": base_id,
            "amend_id": amend_id,
            "html_url": exp.json().get("html_url"),
            "pdf_url": exp.json().get("pdf_url"),
        }
    except Exception as e:  # pragma: no cover
        raise HTTPException(502, f"Detail error: {e}")
