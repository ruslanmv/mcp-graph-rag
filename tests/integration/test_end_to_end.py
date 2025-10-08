from __future__ import annotations
import os
import time
import json
import requests
import pytest

# Import ingestion runner directly
from apps.ingestion.run_once import run as ingest_run

KNOW = os.getenv("KNOWLEDGE_URL", "http://localhost:8001")
WRIT = os.getenv("WRITER_URL", "http://localhost:8002")
REVW = os.getenv("REVIEW_URL", "http://localhost:8003")
DATA = os.getenv("INGEST_DIR", "datasets/sample_docs")


def _wait_ready(url: str, path: str, timeout_s: int = 20) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            r = requests.get(url + path, timeout=3)
            if r.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


@pytest.mark.integration
def test_end_to_end_happy_path():
    # Ensure services are reachable
    if not _wait_ready(KNOW, "/docs"):
        pytest.skip("Knowledge service not reachable")
    if not _wait_ready(WRIT, "/docs"):
        pytest.skip("Writer service not reachable")
    if not _wait_ready(REVW, "/docs"):
        pytest.skip("Review service not reachable")

    # 1) Ingestion
    ingest_run(DATA, persist_graph=True, persist_vectors=True)

    # 2) Retrieval
    rq = {"query": "obblighi dell’operatore", "k": 5}
    res = requests.post(f"{KNOW}/search_hybrid", json=rq, timeout=20)
    res.raise_for_status()
    body = res.json()
    chunks = body.get("chunks", [])
    assert len(chunks) >= 1

    # 3) Writer redline
    base_txt = open(os.path.join(DATA, "italian_norm_sample1.txt"), "r", encoding="utf-8").read()
    amend_txt = open(os.path.join(DATA, "italian_norm_sample2.txt"), "r", encoding="utf-8").read()
    rr = requests.post(f"{WRIT}/make_redline", json={"base_text": base_txt, "amend_text": amend_txt, "mode": "semantic"}, timeout=30)
    rr.raise_for_status()
    red = rr.json()
    assert "html" in red and "legend" in red

    # 4) Policy validation
    cites = [{"anchor": (chunks[0].get("article") or "art3")}]
    # ensure at least two citations for policy min
    if len(chunks) > 1:
        cites.append({"anchor": chunks[1].get("article") or "art4"})
    vr = requests.post(f"{REVW}/validate_policy", json={"answer": red["html"], "citations": cites, "pii_mode": "standard"}, timeout=15)
    vr.raise_for_status()
    vbody = vr.json()
    assert vbody.get("ok") is True, f"policy issues: {json.dumps(vbody)}"

    # 5) Review open + commit
    orr = requests.post(f"{REVW}/open_review", json={"payload": {"node_id": "doc:italian_norm_sample1_txt"}, "reviewers": ["legal@org"], "sla": "P2D"}, timeout=15)
    orr.raise_for_status()
    rid = orr.json().get("review_id")
    assert rid
    cr = requests.post(f"{REVW}/commit_decision", json={"review_id": rid, "decision": "APPROVE", "notes": "LGTM"}, timeout=15)
    cr.raise_for_status()
    assert cr.json().get("status") == "CLOSED"
