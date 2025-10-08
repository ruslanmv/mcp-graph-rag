from __future__ import annotations
import pytest


def test_redline_endpoint_smoke(monkeypatch: pytest.MonkeyPatch):
    # Directly test the service implementation with a small diff
    from apps.mcp_writer.service.redline import make_redline
    monkeypatch.setenv("S3_ENDPOINT", "http://minio:9000")
    monkeypatch.setenv("S3_BUCKET", "docs")

    # Monkeypatch S3 methods to avoid network dependency
    from apps.mcp_writer.service import redline as rl
    rl._get_text = lambda key: "riga1\nriga2 base" if 'base' in key else "riga1\nriga2 amend"
    
    # Mock boto3 client and its methods
    class MockS3Client:
        def put_object(self, *args, **kwargs):
            return None
        def generate_presigned_url(self, *args, **kwargs):
            return "http://fake-url.com/redline.html"

    monkeypatch.setattr(rl, "s3", MockS3Client())

    out = make_redline("base.txt", "amend.txt")
    assert out.get("artifact_ids") and "redlines/rl_base.txt_amend.txt.html" in out["artifact_ids"][0]
    assert out.get("urls") and "http" in out["urls"][0]
