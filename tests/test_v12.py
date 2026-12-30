"""v1.2.0 Phase 4 Final tests (carried into v2.0.0): simulation suite, executive summary,
honest compliance mapping, docs index, demo script."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.final_suite import (compliance_mapping, executive_summary,
                             run_attack_simulation_suite)
from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


def test_version_phase_final():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0" and h["phase"] == "professional-frontend-8-layers"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "2.0.0"
    assert info["package"]["published_to_pypi"] is False
    assert "docs/index.md" in info["docs"]


def test_simulation_suite_all_phases_pass():
    result = run_attack_simulation_suite()
    assert result["all_passed"] and result["passed"] == result["total"] >= 15
    phases = {c["phase"] for c in result["checks"]}
    assert {"Phase 1", "Phase 3", "Phase 4"} <= phases
    assert result["demo"]["detection_at_transaction"] == 1
    assert result["demo"]["protected_percent"] == 100.0
    assert result["demo"]["normal_traffic"]["blocked"] == 0
    assert len(result["checksum"]) == 64
    assert "synthetic" in result["honest_scope"].lower()


def test_simulation_suite_endpoint():
    r = client.get("/api/v1/simulation/suite")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["all_passed"] is True and body["data"] == "synthetic only"


def test_compliance_mapping_honest_not_certified():
    mapping = compliance_mapping()
    assert mapping["certified"] is False
    assert all(m["certified"] is False for m in mapping["mapping"])
    frameworks = " ".join(m["framework"] for m in mapping["mapping"])
    assert "RBI" in frameworks and "PCI-DSS" in frameworks
    assert "ISO 27001" in frameworks
    assert "NOT" in mapping["disclaimer"]
    r = client.get("/api/v1/compliance/mapping")
    assert r.status_code == 200 and r.json()["certified"] is False


def test_executive_summary_and_page():
    summary = executive_summary({"total": 0}, {"open": 0}, {"valid": True})
    assert summary["simulation"]["all_passed"] is True
    assert summary["compliance"]["certified"] is False
    r = client.get("/api/v1/executive/summary")
    assert r.status_code == 200, r.text
    assert r.json()["version"] == "2.0.0"
    page = client.get("/executive")
    assert page.status_code == 200
    assert "Executive" in page.text and "v2.0.0" in page.text
    assert "not" in page.text.lower() and "certification" in page.text.lower()


def test_dashboard_phase4_final():
    page = client.get("/").text
    assert "v2.0.0" in page and "Phase 5" in page


def test_docs_index_demo_script_release_notes():
    index = (ROOT / "docs" / "index.md").read_text()
    assert "compliance-mapping.md" in index and "demo-script.md" in index
    assert "synthetic" in index.lower()
    script = (ROOT / "docs" / "demo-script.md").read_text()
    assert "final_demo.py" in script and "1930" not in script.split("Close")[0]
    assert (ROOT / "final_demo.py").exists()
    notes = (ROOT / "RELEASE_NOTES_v1.2.0.md").read_text()
    assert "Phase 4 Final" in notes and "synthetic" in notes.lower()
    assert "not" in notes.lower() and "certification" in notes.lower()
