from __future__ import annotations
from apps.mcp_writer.service.redline import make_redline
from apps.mcp_writer.service import redline as rl

def test_redline_is_deterministic(monkeypatch):
    rl._get_text = lambda key: "riga1\nriga2 base" if key == "base.txt" else "riga1\nriga2 amend"
    
    class MockS3Client:
        def put_object(self, *args, **kwargs): return
        def generate_presigned_url(self, *args, **kwargs): return "http://fake"

    monkeypatch.setattr(rl, "s3", MockS3Client())
    
    out1 = make_redline("base.txt", "amend.txt")
    out2 = make_redline("base.txt", "amend.txt")
    assert out1["artifact_ids"][0].split("/")[-1] == out2["artifact_ids"][0].split("/")[-1]
