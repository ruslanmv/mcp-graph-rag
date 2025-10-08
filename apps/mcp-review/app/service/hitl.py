from __future__ import annotations
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from neo4j import GraphDatabase

from libs.clients.storage_client import Storage
from libs.clients.sql_client import init_db, get_session, AuditEvent

# Initialize local SQLite schema if needed
init_db()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _neo4j_session():
    try:
        drv = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        return drv.session()
    except Exception:
        return None


def _s3_put_json(key: str, payload: Dict[str, Any]) -> str:
    s = Storage()
    return s.put_bytes(key, json.dumps(payload, ensure_ascii=False).encode("utf-8"), content_type="application/json")


def open_review_task(payload: Dict[str, Any], *, reviewers: list[str] | None = None, sla: Optional[str] = None) -> Dict[str, Any]:
    review_id = f"rev:{uuid.uuid4()}"
    record = {
        "review_id": review_id,
        "status": "OPEN",
        "reviewers": reviewers or [],
        "sla": sla,
        "payload": payload,
        "created_at": _utcnow(),
    }

    # Audit (SQLite)
    with get_session() as sess:
        evt = AuditEvent(kind="review_open", details=record)
        sess.add(evt)
        sess.commit()

    # S3 artifact
    _s3_put_json(f"audit/reviews/{review_id}.json", record)

    # Optional: create a :Review node in Neo4j
    sess_neo = _neo4j_session()
    if sess_neo:
        try:
            cy = (
                "MERGE (r:Review {review_id:$id}) "
                "SET r.status=$status, r.created_at=$created_at, r.sla=$sla, r.reviewers=$reviewers "
                "WITH r "
                "FOREACH (nid IN CASE WHEN $payload.node_id IS NULL THEN [] ELSE [$payload.node_id] END | "
                "  MERGE (n:Base {node_id:nid}) MERGE (r)-[:OF]->(n)) "
                "RETURN r.review_id AS id"
            )
            sess_neo.run(cy, id=review_id, status="OPEN", created_at=record["created_at"], sla=sla, reviewers=reviewers or [], payload=payload).single()
        finally:
            sess_neo.close()

    return {"review_id": review_id, "status": "OPEN"}


def commit_decision_task(review_id: str, decision: str, *, notes: Optional[str] = None) -> Dict[str, Any]:
    record = {
        "review_id": review_id,
        "decision": decision,
        "notes": notes,
        "closed_at": _utcnow(),
    }

    # Audit (SQLite)
    with get_session() as sess:
        evt = AuditEvent(kind="review_decision", details=record)
        sess.add(evt)
        sess.commit()

    # S3 artifact
    _s3_put_json(f"audit/reviews/{review_id}-decision.json", record)

    # Update Neo4j :Review node
    sess_neo = _neo4j_session()
    if sess_neo:
        try:
            cy = (
                "MATCH (r:Review {review_id:$id}) "
                "SET r.status=$status, r.decision=$decision, r.notes=$notes, r.closed_at=$closed_at "
                "RETURN r.review_id AS id"
            )
            sess_neo.run(cy, id=review_id, status="CLOSED", decision=decision, notes=notes, closed_at=record["closed_at"]).single()
        finally:
            sess_neo.close()

    return {"review_id": review_id, "status": "CLOSED", "decision": decision}


def log_feedback_event(session_id: str, tag: str, note: str) -> Dict[str, Any]:
    record = {"session_id": session_id, "tag": tag, "note": note, "ts": _utcnow()}
    with get_session() as sess:
        evt = AuditEvent(kind="feedback", details=record)
        sess.add(evt)
        sess.commit()
    _s3_put_json(f"audit/feedback/{session_id}-{uuid.uuid4()}.json", record)
    return {"ok": True}
