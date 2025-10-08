from __future__ import annotations
import json, os
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter()
RULES_PATH = os.getenv("REVIEW_RULES", "configs/policies/review_rules.json")

class ValidateRequest(BaseModel):
    answer: str
    citations: List[Dict[str, Any]]
    pii_mode: str = "standard"

def _load_rules() -> Dict[str, Any]:
    try:
        with open(RULES_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"min_citation_ratio": 0.3, "forbidden_terms": ["password", "segreto"], "max_length": 20000}

def _citation_coverage(answer_html: str, citations: List[Dict[str, Any]]) -> float:
    if not answer_html or not citations:
        return 0.0
    paras = [p for p in answer_html.split("<p") if "/p>" in p]
    return min(1.0, len(citations) / max(1, len(paras)))

def _contains_forbidden(answer_html: str, terms: List[str]) -> List[str]:
    txt = answer_html.lower()
    return [t for t in terms if t.lower() in txt]

@router.post("/validate_policy")
def validate_policy(req: ValidateRequest):
    rules = _load_rules()
    coverage = _citation_coverage(req.answer, req.citations)
    forbidden = _contains_forbidden(req.answer, rules.get("forbidden_terms", []))
    length_ok = len(req.answer) <= int(rules.get("max_length", 20000))
    ok = coverage >= float(rules.get("min_citation_ratio", 0.3)) and not forbidden and length_ok
    findings = []
    if coverage < float(rules.get("min_citation_ratio", 0.3)):
        findings.append({"type": "citation", "msg": "Insufficient citation coverage", "value": coverage})
    if forbidden:
        findings.append({"type": "forbidden", "msg": "Forbidden terms present", "terms": forbidden})
    if not length_ok:
        findings.append({"type": "length", "msg": "Answer too long"})
    return {"ok": ok, "coverage": coverage, "findings": findings}
