from __future__ import annotations
from typing import List, Dict, Any, Tuple

# Simple validators for temporal overlaps, dangling citations, contradictions, and mapping multiplicities

def check_temporal_overlaps(edges: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    def interval(e):
        return (e.get("valid_from"), e.get("valid_to"))
    issues = []
    by_key: Dict[Tuple[str, str, str], List[Tuple[str, str]]] = {}
    for e in edges:
        key = (e.get("src"), e.get("rel"), e.get("dst"))
        by_key.setdefault(key, []).append(interval(e))
    for key, intervals in by_key.items():
        intervals = [iv for iv in intervals if any(iv)]
        if len(intervals) > 1:
            issues.append({"edge": key, "problem": "temporal_overlap", "count": len(intervals)})
    return issues


def check_dangling_citations(edges: List[Dict[str, Any]], node_ids: List[str]) -> List[Dict[str, Any]]:
    node_set = set(node_ids)
    issues = []
    for e in edges:
        if e.get("rel") == "CITA" and (e.get("dst") not in node_set):
            issues.append({"edge": (e.get("src"), e.get("dst")), "problem": "dangling_citation"})
    return issues


def check_contradictions(edges: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    issues = []
    pairs = set()
    for e in edges:
        key = (e.get("src"), e.get("dst"))
        rel = e.get("rel")
        if rel == "ABROGA" and (key, "MODIFICA") in pairs:
            issues.append({"edge": key, "problem": "abroga_vs_modifica"})
        pairs.add((key, rel))
    return issues


def check_mapping_multiplicity(edges: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    issues = []
    seen = {}
    for e in edges:
        if e.get("rel") == "ALIGNS_WITH":
            src = e.get("src")
            seen.setdefault(src, set()).add(e.get("dst"))
    for src, dsts in seen.items():
        if len(dsts) > 1:
            issues.append({"node": src, "problem": "one_to_one_violation", "targets": list(dsts)})
    return issues
