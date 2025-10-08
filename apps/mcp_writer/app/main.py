from __future__ import annotations
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

from apps.mcp_writer.service.draft import draft_answer as svc_draft
from apps.mcp_writer.service.redline import make_redline as svc_redline
from apps.mcp_writer.service.render import render_output as svc_render

app = FastAPI(title="Writer MCP", version="0.2.0")


class DraftRequest(BaseModel):
    context_chunks: List[Dict[str, Any]]
    subgraph: Dict[str, Any] = {}
    style: str = "concise"
    audience: str = "legal"


class RedlineRequest(BaseModel):
    base_doc_id: str
    amendment_doc_id: str
    mode: str = "semantic"  # or "token"


class RenderRequest(BaseModel):
    output_html: str
    format: str = "pdf"  # or "docx" or "html"


@app.post("/draft_answer")
def draft_answer(req: DraftRequest):
    return svc_draft(req.context_chunks, req.subgraph, style=req.style, audience=req.audience)


@app.post("/make_redline")
def make_redline(req: RedlineRequest):
    return svc_redline(req.base_doc_id, req.amendment_doc_id, mode=req.mode)


@app.post("/render")
def render(req: RenderRequest):
    return svc_render(req.output_html, fmt=req.format)
