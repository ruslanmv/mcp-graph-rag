from __future__ import annotations
from typing import Dict, Any
from ..tools_mcp import search_hybrid, expand_graph, draft_answer, make_redline, validate_policy


def run_flow(query: str, *, want_redline: bool = False, base_id: str | None = None, amend_id: str | None = None) -> Dict[str, Any]:
    sr = search_hybrid(query, k=8)
    anchors = [a.get("anchor") for a in sr.get("anchors", []) if a]
    gr = expand_graph(anchors, d=None, h=2)
    ctx = {"chunks": sr.get("chunks", []), "nodes": gr.get("nodes", []), "edges": gr.get("edges", [])}

    draft = draft_answer(ctx)

    artifacts = []
    if want_redline and base_id and amend_id:
        red = make_redline(base_id, amend_id, mode="semantic")
        artifacts = red.get("artifact_ids", [])

    val = validate_policy(draft.get("answer_html", ""), draft.get("citations", []))

    return {
        "answer": draft.get("answer_html"),
        "citations": draft.get("citations", []),
        "artifacts": artifacts,
        "governance": val,
    }
