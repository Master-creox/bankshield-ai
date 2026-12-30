"""v1.0.0 Phase 4 Upgrade stable-release hardening tests."""
import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.hardening import (TTLCache, max_body_bytes, production_readiness,
                           safe_request_id)
from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]


def test_version_phase_and_release_info():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0" and h["phase"] == "professional-frontend-8-layers"
    assert h["prototype"] is True and h["data"] == "synthetic only"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "2.0.0"
    assert info["package"]["published_to_pypi"] is False
    assert info["sbom"] == "docs/sbom.cyclonedx.json"


def test_security_review_honest_blockers():
    r = client.get("/api/v1/security/review")
    assert r.status_code == 200
    body = r.json()
    assert body["production_ready"] is False  # prototype, always
    assert body["prototype"] is True
    assert isinstance(body["config_blockers"], list)


def test_production_readiness_env_matrix():
    demo = production_readiness({})
    assert demo["config_blockers"]  # no keys in demo env
    hardened = production_readiness({
        "BANKSHIELD_ADMIN_API_KEY": "x", "BANKSHIELD_ANALYST_API_KEY": "y",
        "BANKSHIELD_VIEWER_API_KEY": "z", "BANKSHIELD_ENCRYPTION_KEY": "k",
        "BANKSHIELD_WAF_ENABLED": "true", "BANKSHIELD_WAF_MODE": "block",
        "BANKSHIELD_WEBHOOK_URL": "https://example.invalid/hook",
        "BANKSHIELD_WEBHOOK_SECRET": "s"})
    assert hardened["config_blockers"] == []
    assert hardened["production_ready"] is False  # still a prototype
    bad = production_readiness({"BANKSHIELD_MFA_DEMO_MODE": "true",
                                "BANKSHIELD_WAF_MODE": "log"})
    assert any("MFA demo" in b for b in bad["config_blockers"])
    assert any("WAF" in b for b in bad["config_blockers"])
    # secret values never leak
    assert "x" not in json.dumps(hardened["checks_passed"])


def test_body_size_limit_413(monkeypatch):
    monkeypatch.setenv("BANKSHIELD_MAX_BODY_BYTES", "1024")
    big = {"tenant_id": "t", "account_id": "A" * 5000,
           "device_id": "d", "ip": "203.0.113.1"}
    r = client.post("/api/v1/events/login", json=big)
    assert r.status_code == 413
    assert r.json()["error"]["details"]["max_body_bytes"] == 1024


def test_max_body_bytes_clamping():
    assert max_body_bytes({}) == 262_144
    assert max_body_bytes({"BANKSHIELD_MAX_BODY_BYTES": "10"}) == 1024
    assert max_body_bytes({"BANKSHIELD_MAX_BODY_BYTES": "999999999"}) == 10 * 1024 * 1024
    assert max_body_bytes({"BANKSHIELD_MAX_BODY_BYTES": "junk"}) == 262_144


def test_request_id_sanitized():
    assert safe_request_id("abc-123_X.y") == "abc-123_X.y"
    assert safe_request_id("bad\r\nInjected: 1") != "bad\r\nInjected: 1"
    assert safe_request_id("x" * 200) != "x" * 200
    r = client.get("/api/v1/health",
                   headers={"X-Request-Id": "evil id with spaces"})
    assert r.headers["X-Request-Id"] != "evil id with spaces"
    r2 = client.get("/api/v1/health", headers={"X-Request-Id": "trace-42"})
    assert r2.headers["X-Request-Id"] == "trace-42"


def test_numeric_input_bounds():
    base = {"transaction_id": "TXN-V10", "from_account": "ACC-1",
            "to_account": "ACC-2", "amount": 100}
    assert client.post("/api/v1/transactions/score",
                       json={**base, "amount": 2_000_000_000}).status_code == 422
    assert client.post("/api/v1/transactions/score",
                       json={**base, "session_risk": 101}).status_code == 422
    assert client.post("/api/v1/transactions/score",
                       json={**base, "voice_clone_probability": 1.5}).status_code == 422
    assert client.post("/api/v1/transactions/score",
                       json={**base, "amount": -5}).status_code == 422


def test_health_security_cache_labelled():
    first = client.get("/api/v1/health").json()["security"]
    second = client.get("/api/v1/health").json()["security"]
    assert first["cache_ttl_seconds"] == 5.0
    assert second["cache_hit"] is True


def test_ttl_cache():
    calls = []
    cache = TTLCache(ttl_seconds=60)
    value, hit = cache.get(lambda: calls.append(1) or {"n": len(calls)})
    assert value == {"n": 1} and hit is False
    value, hit = cache.get(lambda: calls.append(1) or {"n": len(calls)})
    assert value == {"n": 1} and hit is True
    cache.clear()
    _, hit = cache.get(lambda: {"n": 2})
    assert hit is False


def test_gzip_dashboard():
    r = client.get("/", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200
    assert "v2.0.0" in r.text and "Analyst Workflow" in r.text


def test_sbom_and_docs_present():
    sbom = json.loads((ROOT / "docs" / "sbom.cyclonedx.json").read_text())
    assert sbom["bomFormat"] == "CycloneDX"
    assert sbom["metadata"]["component"]["version"] == "2.0.0"
    names = {c["name"] for c in sbom["components"]}
    assert names == {"fastapi", "uvicorn", "pydantic", "cryptography"}
    for doc in ("migration-v1.md", "security-review-v1.md",
                "dependency-audit.md", "performance.md"):
        text = (ROOT / "docs" / doc).read_text()
        assert "synthetic" in text.lower() or "prototype" in text.lower()


def test_package_metadata_final_not_published():
    text = (ROOT / "pyproject.toml").read_text()
    assert 'version = "2.0.0"' in text
    assert "Development Status :: 4 - Beta" in text  # honest, not 5/Stable
    assert os.environ.get("BANKSHIELD_PUBLISH_PYPI") is None
