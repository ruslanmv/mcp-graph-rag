from __future__ import annotations
from apps.mcp_writer.app.service.draft import draft_answer, DraftRequest

def test_draft_preserves_anchors():
    req = DraftRequest(
        context_chunks=[
            {"chunk_id":"c1","text":"Testo 1","article":"3"},
            {"chunk_id":"c2","text":"Testo 2","article":"5"},
        ],
        subgraph={"nodes":[{"node_id":"art:3","title":"Articolo 3"}]}
    )
    out = draft_answer(req)
    assert "data-anchor='3'" in out["answer_html"]
    assert out["citations"] and out["citations"][0]["anchor"] == "3"
