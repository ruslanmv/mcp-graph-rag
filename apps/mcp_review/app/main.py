from __future__ import annotations
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

from apps.mcp_review.service.validate import validate_answer
from apps.mcp_review.service.hitl import open_review_task, commit_decision_task, log_feedback_event

app = FastAPI(title="Review MCP", version="0.2.0")


class ValidateRequest(BaseModel):
    answer: str
    citations: List[Dict[str, Any]]
    pii_mode: str = "standard"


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


@app.post("/validate_policy")
def validate_policy(req: ValidateRequest):
    return validate_answer(req.answer, req.citations, pii_mode=req.pii_mode)


@app.post("/open_review")
def open_review(req: OpenReviewRequest):
    return open_review_task(req.payload, reviewers=req.reviewers, sla=req.sla)


@app.post("/commit_decision")
def commit_decision(req: CommitRequest):
    return commit_decision_task(req.review_id, req.decision, notes=req.notes)


@app.post("/log_feedback")
def log_feedback(req: FeedbackRequest):
    return log_feedback_event(req.session_id, req.tag, req.note)
