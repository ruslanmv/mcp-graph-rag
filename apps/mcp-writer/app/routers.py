from __future__ import annotations
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .service.draft import draft_answer
from .service.redline import make_redline
from .service.render import render_output, export_html_pdf

router = APIRouter()


class DraftRequest(BaseModel):
    context_chunks: list[dict]
    subgraph: dict = {}
    style: str = "concise"
    audience: str = "legal"


class RedlineRequest(BaseModel):
    base_text: Optional[str] = None
    amend_text: Optional[str] = None
    mode: str = "token"  # or "semantic"


class ConsolidatoRequest(BaseModel):
    base_text: Optional[str] = None
    amend_text: Optional[str] = None


class ExportRequest(BaseModel):
    output_html: str
    title: str = "Documento"
    format: str = "pdf"  # pdf|html|docx


@router.post("/draft_answer")
def draft(req: DraftRequest):
    return draft_answer(req.context_chunks, req.subgraph, style=req.style, audience=req.audience)


@router.post("/make_redline")
def redline(req: RedlineRequest):
    if not (req.base_text and req.amend_text):
        raise HTTPException(status_code=400, detail="Provide base_text and amend_text")
    return make_redline(req.base_text, req.amend_text, mode=req.mode)


@router.post("/consolidato")
def consolidato(req: ConsolidatoRequest):
    if not (req.base_text and req.amend_text):
        raise HTTPException(status_code=400, detail="Provide base_text and amend_text")
    # For now, consolidated text equals amended text (already coordinated)
    # In future, apply structured patching per articolo/comma
    return {"html": req.amend_text}


@router.post("/export")
def export(req: ExportRequest):
    return render_output(req.output_html, fmt=req.format, title=req.title)
