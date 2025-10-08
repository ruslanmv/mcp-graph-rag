from __future__ import annotations
import types
import pytest

# We test the orchestrator build_context_bundle by stubbing network calls (_post).
import apps.orchestrator.app.run as orch


def test_build_context_bundle_minimal(monkeypatch: pytest.MonkeyPatch):
    def fake_post(url: str, payload: dict):
        if "/search_hybrid" in url:
            return {
                "chunks": [
                    {
                        "chunk_id": "s1_c0",
                        "source_id": "italian_norm_sample1",
                        "article": "1",
                        "clause": None,
                        "text": "Il presente decreto disciplina le modalità di erogazione...",
                        "score": 0.9,
                        "locators": [{"anchor": "art1"}],
                    }
                ],
                "anchors": [{"anchor": "art1"}],
            }
        if "/expand_graph" in url:
            return {
                "nodes": [
                    {"node_id": "norma:decr1", "type": "Norma", "title": "Decreto 1", "date_effective": "2024-01-01"},
                    {"node_id": "art:decr1:3", "type": "Articolo", "title": "Articolo 3", "date_effective": "2024-01-01"}
                ],
                "edges": [
                    {"src": "norma:decr2", "rel": "MODIFICA", "dst": "art:decr1:3", "valid_from": "2024-07-01", "valid_to": None},
                    {"src": "norma:decr2", "rel": "ABROGA", "dst": "art:decr1:4", "valid_from": "2024-07-01", "valid_to": None}
                ],
                "lineage": {"art:decr1:3": "art:decr1:3_v2"}
            }
        raise AssertionError(f"unexpected URL in stub: {url}")

    monkeypatch.setattr(orch, "_post", fake_post)

    bundle = orch.build_context_bundle("obblighi operatore", as_of_date="2024-12-31", k=4)
    assert "chunks" in bundle and bundle["chunks"], "chunks missing"
    assert "anchors" in bundle and bundle["anchors"], "anchors missing"
    assert "nodes" in bundle and "edges" in bundle
    assert bundle["as_of_date"] == "2024-12-31"
    # minimal shape checks on first chunk
    c0 = bundle["chunks"][0]
    for key in ("chunk_id", "source_id", "text"):
        assert key in c0
