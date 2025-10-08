from __future__ import annotations
import json
import os
import re
from functools import lru_cache
from typing import Any, Dict, List

DEFAULT_POLICY_PATH = os.getenv("REVIEW_POLICY_PATH", "configs/policies/review_rules.json")


@lru_cache(maxsize=1)
def _load_policy(path: str = DEFAULT_POLICY_PATH) -> Dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # Safe defaults
        return {
            "min_citations": 1,
            "require_anchors": True,
            "max_length_chars": 12000,
            "forbid_patterns": [],
            "pii": {
                "standard": {
                    "regex": [
                        {"code": "PII_EMAIL", "pattern": r"[\w\.-]+@[\w\.-]+", "msg": "Email address present"},
                        {"code": "PII_IBAN", "pattern": r"\b[A-Z]{2}\d{2}[A-Z0-9]{1,30}\b", "msg": "IBAN-like sequence present"},
                        {"code": "PII_CF", "pattern": r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", "msg": "Codice Fiscale-like sequence present"},
                    ],
                    "allow_if_cited": False,
                }
            },
        }


def _check_pii(answer: str, mode_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    for rx in mode_cfg.get("regex", []):
        pat = re.compile(rx.get("pattern", ""))
        if pat.search(answer or ""):
            issues.append({"code": rx.get("code", "PII"), "msg": rx.get("msg", "PII detected"), "path": "answer"})
    return issues


def validate_answer(answer: str, citations: List[Dict[str, Any]], pii_mode: str = "standard") -> Dict[str, Any]:
    """Validate an answer and citations using JSON policy rules.

    Returns: { ok: bool, issues: [ {code, msg, path} ] }
    """
    policy = _load_policy()
    issues: List[Dict[str, Any]] = []

    # length
    max_len = int(policy.get("max_length_chars", 12000))
    if answer and len(answer) > max_len:
        issues.append({"code": "LEN_OVER", "msg": f"Answer length {len(answer)} exceeds {max_len}", "path": "answer"})

    # citations
    min_cit = int(policy.get("min_citations", 1))
    if len(citations or []) < min_cit:
        issues.append({"code": "CITATIONS_MISSING", "msg": f"At least {min_cit} citations required", "path": "citations"})

    if policy.get("require_anchors", True):
        if not all(bool(c.get("anchor")) for c in (citations or [])):
            issues.append({"code": "ANCHOR_REQUIRED", "msg": "All citations must include an anchor", "path": "citations[*].anchor"})

    # forbidden patterns
    for pat in policy.get("forbid_patterns", []):
        try:
            if re.search(pat, answer or "", flags=re.IGNORECASE):
                issues.append({"code": "FORBIDDEN_TEXT", "msg": f"Forbidden pattern matched: {pat}", "path": "answer"})
        except re.error:
            # Skip invalid regex entries
            continue

    # PII
    pii_cfg = policy.get("pii", {}).get(pii_mode, policy.get("pii", {}).get("standard", {}))
    issues.extend(_check_pii(answer or "", pii_cfg))

    return {"ok": len(issues) == 0, "issues": issues}
