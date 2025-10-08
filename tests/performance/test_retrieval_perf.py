from __future__ import annotations
import time
import pytest
from libs.clients import vector_client as vdb

@pytest.mark.performance
def test_search_hybrid_latency_under_200ms(monkeypatch):
    # monkeypatch embed to deterministic small work
    monkeypatch.setattr(vdb, "_embed", lambda s, dim=vdb.VECTOR_DIM: [0.0]*dim)
    t0 = time.perf_counter()
    vdb.search_hybrid("continuità del servizio", k=3)
    dt = (time.perf_counter() - t0) * 1000
    assert dt < 200.0, f"hybrid search too slow: {dt:.1f}ms"
