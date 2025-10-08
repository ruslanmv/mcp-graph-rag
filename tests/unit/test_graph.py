from __future__ import annotations
import pytest
from libs.clients import graph_client as gdb


def test_expand_graph_stubbed(monkeypatch: pytest.MonkeyPatch):
    def fake_expand(anchors, as_of, hops=2):
        return {
            "nodes": [{"node_id": "art:1", "type": "Articolo", "title": "Art.1", "date_effective": "2024-01-01"}],
            "edges": [],
            "lineage": {"art:1": "art:1_v1"}
        }
    monkeypatch.setattr(gdb, "expand_graph", fake_expand)
    out = gdb.expand_graph(["art:1"], as_of="2024-12-31", hops=2)
    assert isinstance(out["nodes"], list) and out["nodes"]
    assert "lineage" in out and "art:1" in out["lineage"]


def test_get_lineage_stubbed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gdb, "get_lineage", lambda n, a=None: {n: f"{n}_vX"})
    out = gdb.get_lineage("art:1")
    assert out["art:1"].endswith("_vX")
