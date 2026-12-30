"""v1.8.0 Phase 5 Level 5 Final Advance Upgrade tests: unified
control center, health score, final all-level simulation, executive
Phase 5 report."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.graph import MuleGraph
from app.main import app
from app.phase5 import ModelRegistry, StreamBroker
from app.phase5_level5 import (HEALTH_WEIGHTS, LEVELS, control_center,
                               executive_phase5_report,
                               final_phase5_simulation, health_score)
from app.phase5_level2 import ExactlyOnceStream
from app.phase5_level3 import SchemaRegistry
from app.phase5_level4 import WindowStream
from app.phase5_upgrade import BackpressureStream
from app.store import Store

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


def _center_parts():
    return (Store(":memory:"), MuleGraph(), ModelRegistry(),
            StreamBroker(), BackpressureStream(),
            ExactlyOnceStream(), SchemaRegistry(), WindowStream())


def test_version_phase5_level5_final():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "1.8.0"
    assert h["phase"] == "phase-5-level-5-final"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "1.8.0"
    assert info["release"] == "Phase 5 Level 5 Final Advance Upgrade"
    assert "docs/phase5-level-5-final.md" in info["docs"]
    assert info["package"]["published_to_pypi"] is False


# --- health score ----------------------------------------------------------
def test_health_score_perfect_state():
    result = health_score(
        stream={"consumer_lag": 0, "pressure_level": "normal",
                "dead_letter_count": 0, "exactly_once_holds": True,
                "schema_subjects": 2, "window_rejected_capacity": 0},
        graph={"max_ring_risk": 40, "growing_rings": 0,
               "priority_review_rings": 0},
        model={"degraded_models": 0, "watch_models": 0,
               "fairness_verdict": "pass"},
        operations={"sla_breached": 0, "unassigned_p1": 0,
                    "correlation_clusters": 0,
                    "audit_chain_valid": True})
    assert result["score"] == 100.0
    assert result["grade"] == "A" and result["status"] == "healthy"
    assert result["deductions"] == []
    assert result["weights"] == HEALTH_WEIGHTS
    assert sum(HEALTH_WEIGHTS.values()) == 1.0


def test_health_score_deductions_are_labelled():
    result = health_score(
        stream={"consumer_lag": 100, "pressure_level": "critical",
                "dead_letter_count": 3, "exactly_once_holds": False,
                "schema_subjects": 0, "window_rejected_capacity": 40},
        graph={"max_ring_risk": 90, "growing_rings": 2,
               "priority_review_rings": 1},
        model={"degraded_models": 1, "watch_models": 1,
               "fairness_verdict": "review"},
        operations={"sla_breached": 2, "unassigned_p1": 1,
                    "correlation_clusters": 2,
                    "audit_chain_valid": False})
    assert result["score"] < 60
    assert result["status"] in ("degraded", "critical")
    components = {d["component"] for d in result["deductions"]}
    assert components == {"stream", "graph", "model", "operations"}
    assert all(d["points"] > 0 and d["reason"]
               for d in result["deductions"])
    assert result["recommended_actions"]
    assert "not a safety certification" in result["note"]


def test_health_score_components_clamped():
    result = health_score(
        stream={"consumer_lag": 100000,
                "pressure_level": "critical",
                "dead_letter_count": 100,
                "exactly_once_holds": False, "schema_subjects": 0,
                "window_rejected_capacity": 100000},
        graph={"max_ring_risk": 100, "growing_rings": 50,
               "priority_review_rings": 50},
        model={"degraded_models": 50, "watch_models": 50,
               "fairness_verdict": "review"},
        operations={"sla_breached": 50, "unassigned_p1": 50,
                    "correlation_clusters": 50,
                    "audit_chain_valid": False})
    assert all(0 <= v <= 100
               for v in result["components"].values())
    assert 0 <= result["score"] <= 100


# --- control center --------------------------------------------------------
def test_control_center_aggregates_all_levels():
    center = control_center(*_center_parts())
    assert center["version"] == "1.8.0"
    assert center["phase"] == "phase-5-level-5-final"
    assert center["read_only"] is True
    assert center["levels"] == LEVELS and len(LEVELS) == 6
    for section in ("stream", "graph", "model", "operations",
                    "health"):
        assert section in center
    assert center["stream"]["schema_registry"]["subject_count"] >= 2
    assert center["stream"]["exactly_once"]["exactly_once_holds"]
    assert center["model"]["registry"]["models"]
    assert center["operations"]["queue"]["tenant_id"] == \
        "default-bank"
    assert center["checksum"]
    assert "synthetic" in center["honest_scope"].lower()


def test_control_center_api_and_health_api():
    r = client.get("/api/v1/phase5/control-center")
    assert r.status_code == 200
    body = r.json()
    assert body["release"] == "Phase 5 Level 5 Final Advance Upgrade"
    assert 0 <= body["health"]["score"] <= 100
    r = client.get("/api/v1/phase5/health")
    assert r.status_code == 200
    health = r.json()
    assert health["tenant_id"] == "default-bank"
    assert set(health["components"]) == set(HEALTH_WEIGHTS)
    assert health["grade"] in "ABCDE"


def test_control_center_tenant_scoped():
    r = client.get("/api/v1/phase5/control-center",
                   headers={"X-Tenant-Id": "other-bank"})
    assert r.status_code == 200
    assert r.json()["tenant_id"] == "other-bank"
    assert r.json()["operations"]["queue"]["tenant_id"] == \
        "other-bank"


# --- final simulation ------------------------------------------------------
def test_final_simulation_all_levels_pass():
    result = final_phase5_simulation()
    assert result["all_passed"] is True
    assert result["passed"] == result["total"] == 20
    levels = {c["level"] for c in result["checks"]}
    assert levels == {"Phase 5", "Upgrade 1", "Level 2", "Level 3",
                      "Level 4", "Level 5 Final"}
    assert result["isolated"] is True
    assert 0 <= result["health"]["score"] <= 100
    assert result["checksum"]


def test_final_simulation_is_repeatable():
    first = final_phase5_simulation(seed=7)
    second = final_phase5_simulation(seed=7)
    assert first["passed"] == second["passed"] == 20
    assert first["checksum"] == second["checksum"]


def test_final_simulation_api():
    r = client.post("/api/v1/phase5/final-simulation")
    assert r.status_code == 200
    body = r.json()
    assert body["all_passed"] is True
    assert body["total"] == 20
    assert "Level 5 Final" in body["levels_covered"][-1]


# --- executive report ------------------------------------------------------
def test_executive_report_json_and_markdown():
    report = executive_phase5_report(*_center_parts())
    assert report["version"] == "1.8.0"
    assert report["final_simulation"]["passed"] == 20
    assert report["final_simulation"]["all_passed"] is True
    assert report["health"]["score"] >= 0
    assert "Executive Phase 5 Report" in report["markdown"]
    assert "not" in report["markdown"].lower()
    assert "synthetic" in report["markdown"].lower()
    assert report["checksum"]


def test_executive_report_without_simulation():
    report = executive_phase5_report(*_center_parts(),
                                     run_simulation=False)
    assert report["final_simulation"] is None
    assert "Not run" in report["markdown"]


def test_executive_report_api_formats():
    r = client.get("/api/v1/phase5/executive-report")
    assert r.status_code == 200
    assert r.json()["final_simulation"]["total"] == 20
    r = client.get(
        "/api/v1/phase5/executive-report?format=markdown"
        "&run_simulation=false")
    assert r.status_code == 200
    assert "Executive Phase 5 Report" in r.text
    r = client.get("/api/v1/phase5/executive-report?format=bogus")
    assert r.status_code == 422


# --- dashboard / docs / notes ----------------------------------------------
def test_dashboard_and_notes_level5_final():
    page = client.get("/").text
    assert "v1.8.0" in page
    assert "Phase 5 Level 5 Final" in page
    assert "Unified control center" in page
    assert "Health score" in page
    notes = (ROOT / "RELEASE_NOTES_v1.8.0.md").read_text()
    assert "Phase 5 Level 5 Final Advance Upgrade" in notes
    assert "not published to pypi" in notes.lower()
    doc = (ROOT / "docs" / "phase5-level-5-final.md").read_text()
    assert "control-center" in doc
    assert "synthetic" in doc.lower()
