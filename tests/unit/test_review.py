from __future__ import annotations
from apps.mcp_review.app.service.validate import validate_policy, ValidateRequest

def test_validate_policy_ok():
    req = ValidateRequest(answer="<p>a</p><p>b</p>", citations=[{"anchor":"art:3"},{"anchor":"art:5"}])
    out = validate_policy(req)
    assert out["ok"] is True
    assert out["coverage"] >= 1.0/2.0

def test_validate_policy_forbidden():
    req = ValidateRequest(answer="<p>password appears</p>", citations=[{"anchor":"art:3"}])
    out = validate_policy(req)
    assert out["ok"] is False
    assert any(f["type"] == "forbidden" for f in out["findings"])
