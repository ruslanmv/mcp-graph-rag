from __future__ import annotations
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from libs.clients.sql_client import get_session, AuditEvent, init_db

router = APIRouter()
init_db()

class OpenReviewRequest(BaseModel):
    payload: Dict[str, Any]
    reviewers: List[str] = []
    sla: Optional[str] = None

class CommitRequest(BaseModel):
    review_id: str
    decision: str
    notes: Optional[str] = None

class FeedbackRequest(BaseModel):
    session_id: str
    tag: str
    note: str

@router.post("/open_review")
def open_review(req: OpenReviewRequest):
    with get_session() as s:
        evt = AuditEvent(kind="review_open", details=req.payload)
        s.add(evt); s.commit()
        return {"review_id": f"rev_{evt.id}"}

@router.post("/commit_decision")
def commit_decision(req: CommitRequest):
    with get_session() as s:
        evt = AuditEvent(kind="review_commit", details=req.model_dump())
        s.add(evt); s.commit()
        return {"audit_id": f"audit_{evt.id}"}

@router.post("/log_feedback")
def log_feedback(req: FeedbackRequest):
    with get_session() as s:
        evt = AuditEvent(kind="feedback", details=req.model_dump())
        s.add(evt); s.commit()
        return {"ok": True}
