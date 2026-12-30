"""v1.6.0 Phase 5 Upgrade Level 3 tests (carried into v2.0.0): schema registry simulation,
fraud-ring temporal evolution, fairness audit, shift handover."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.graph import MuleGraph
from app.main import app
from app.phase5_level3 import (SchemaRegistry, compatibility_report,
                               fairness_audit, fraud_ring_evolution,
                               shift_handover_report)
from app.store import Store

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


def test_version_phase5_upgrade_level3():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0"
    assert h["phase"] == "professional-frontend-8-layers"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "2.0.0"
    assert info["release"] == "Professional Frontend Upgrade — 8 Layers"
    assert "docs/phase5-upgrade-level-3.md" in info["docs"]
    assert info["package"]["published_to_pypi"] is False


# --- schema registry -------------------------------------------------------
def test_schema_registry_seeded_subjects():
    registry = SchemaRegistry()
    listing = registry.list_subjects()
    subjects = {s["subject"]: s for s in listing["subjects"]}
    assert subjects["transactions-value"]["versions"] == 2
    assert subjects["transactions-value"]["compatibility"] == "BACKWARD"
    assert subjects["alerts-value"]["compatibility"] == "FULL"
    latest = registry.get("transactions-value")
    assert latest["version"] == 2
    assert "channel" in latest["fields"]
    assert registry.get("transactions-value", 1)["version"] == 1
    assert registry.get("nope") is None


def test_compatibility_modes_backward_forward_full():
    old = {"a": "string", "b": {"type": "number", "required": True}}
    add_optional = {**old, "c": {"type": "string", "required": False}}
    add_required = {**old, "c": {"type": "string", "required": True}}
    add_default = {**old, "c": {"type": "string", "required": True,
                                 "default": "x"}}
    remove_required = {"a": "string"}
    type_change = {"a": "integer", "b": "number"}
    assert compatibility_report(old, add_optional, "FULL")["compatible"]
    assert compatibility_report(old, add_default, "BACKWARD")["compatible"]
    assert not compatibility_report(
        old, add_required, "BACKWARD")["compatible"]
    assert compatibility_report(
        old, add_required, "FORWARD")["compatible"]
    assert compatibility_report(
        old, remove_required, "BACKWARD")["compatible"]
    assert not compatibility_report(
        old, remove_required, "FORWARD")["compatible"]
    assert not compatibility_report(old, type_change, "NONE")[
        "compatible"] is False  # NONE allows anything, but reports it
    report = compatibility_report(old, type_change, "FULL")
    assert report["type_changed_fields"] == ["a"]
    assert not report["compatible"]
    with pytest.raises(ValueError):
        compatibility_report(old, add_optional, "SIDEWAYS")
    with pytest.raises(ValueError):
        compatibility_report(old, {"x": "blob"}, "FULL")


def test_schema_register_refuses_incompatible():
    registry = SchemaRegistry()
    ok = registry.register("payments-value", {"id": "string",
                                              "amount": "number"})
    assert ok["registered"] is True and ok["version"] == 1
    bad = registry.register("payments-value",
                            {"id": "string", "amount": "number",
                             "iban": {"type": "string",
                                      "required": True}})
    assert bad["registered"] is False
    assert "incompatible" in bad["reason"]
    assert registry.get("payments-value")["version"] == 1
    good = registry.register("payments-value",
                             {"id": "string", "amount": "number",
                              "note": {"type": "string",
                                       "required": False}})
    assert good["registered"] is True and good["version"] == 2
    assert good["fingerprint"] != ok["fingerprint"]


def test_schema_validate_payload_types_and_unknown_fields():
    registry = SchemaRegistry()
    valid = registry.validate_payload("transactions-value", {
        "transaction_id": "T1", "from_account": "A", "to_account": "B",
        "amount": 100.5, "decision": "ALLOW", "channel": "upi",
        "surprise": True})
    assert valid["valid"] is True
    assert any("surprise" in w for w in valid["warnings"])
    invalid = registry.validate_payload("transactions-value", {
        "transaction_id": "T1", "amount": "lots"})
    assert invalid["valid"] is False
    assert any("missing required" in e for e in invalid["errors"])
    assert any("must be number" in e for e in invalid["errors"])
    with pytest.raises(ValueError):
        registry.validate_payload("nope", {})


def test_schema_registry_api():
    r = client.get("/api/v1/stream/schema-registry")
    assert r.status_code == 200
    assert r.json()["subject_count"] >= 2
    check = client.post("/api/v1/stream/schema-registry/check", json={
        "subject": "transactions-value",
        "fields": {"transaction_id": "string"}})
    assert check.status_code == 200 and check.json()["exists"] is True
    conflict = client.post("/api/v1/stream/schema-registry", json={
        "subject": "transactions-value",
        "fields": {"transaction_id": "integer"}})
    assert conflict.status_code == 409
    val = client.post("/api/v1/stream/schema-registry/validate", json={
        "subject": "alerts-value",
        "payload": {"alert_id": 1, "account_id": "A",
                    "priority": "P1", "status": "OPEN"}})
    assert val.status_code == 200 and val.json()["valid"] is True
    assert client.get(
        "/api/v1/stream/schema-registry/nope").status_code == 404


# --- fraud-ring temporal evolution -----------------------------------------
def _evolving_graph():
    graph = MuleGraph()
    base = datetime(2026, 12, 30, tzinfo=timezone.utc)
    # Window 1-2: triangle forms. Later: two more members join.
    graph.record("MULE-A", "MULE-B", 90000, base,
                 device="DEV-1", ip="10.0.0.9")
    graph.record("MULE-B", "MULE-C", 85000, base + timedelta(hours=2),
                 device="DEV-1", ip="10.0.0.9")
    graph.record("MULE-C", "MULE-A", 80000, base + timedelta(hours=4),
                 device="DEV-1", ip="10.0.0.9")
    graph.record("MULE-C", "MULE-D", 70000, base + timedelta(hours=20),
                 device="DEV-1", ip="10.0.0.9")
    graph.record("MULE-D", "MULE-E", 65000, base + timedelta(hours=22),
                 device="DEV-1", ip="10.0.0.9")
    graph.record("MULE-E", "MULE-A", 60000, base + timedelta(hours=23),
                 device="DEV-1", ip="10.0.0.9")
    return graph


def test_ring_evolution_tracks_formation_and_growth():
    result = fraud_ring_evolution(_evolving_graph(), windows=4)
    assert result["rings_tracked"] == 1
    tracked = result["tracked_rings"][0]
    assert tracked["final_size"] == 5
    assert tracked["growth"] >= 2
    events = [e["event"] for e in result["events"]]
    assert "formed" in events and "expanded" in events
    expanded = [e for e in result["events"] if e["event"] == "expanded"]
    assert any("MULE-D" in e["new_members"] or "MULE-E" in e["new_members"]
               for e in expanded)
    assert result["snapshots"][-1]["ring_count"] == 1
    assert result["snapshots"][-1]["edges_cumulative"] == 6


def test_ring_evolution_empty_graph_is_honest():
    result = fraud_ring_evolution(MuleGraph(), windows=4)
    assert result["snapshots"] == [] and result["rings_tracked"] == 0
    assert "no timestamped edges" in result["note"]


def test_ring_evolution_api():
    r = client.get("/api/v1/graph/fraud-rings/evolution",
                   params={"windows": 4})
    assert r.status_code == 200
    body = r.json()
    assert body["windows"] == 4 and "snapshots" in body
    assert body["data"] == "synthetic only"


# --- fairness audit ---------------------------------------------------------
def test_fairness_audit_synthetic_cohorts_deterministic():
    first = fairness_audit(sample_size=4000, seed=42)
    second = fairness_audit(sample_size=4000, seed=42)
    assert first["groups"] == second["groups"]
    assert first["group_count"] == 4
    assert 0 <= first["four_fifths_ratio"] <= 1
    assert first["verdict"] in ("pass", "review")
    assert "not fairness certification" in first["note"]
    for group in first["groups"]:
        assert group["total"] > 0
        assert 0 <= group["false_positive_rate"] <= 1


def test_fairness_audit_flags_unfair_counts():
    result = fairness_audit(groups=[
        {"group": "cohort_a", "tp": 90, "fp": 10, "tn": 890, "fn": 10},
        {"group": "cohort_b", "tp": 50, "fp": 200, "tn": 700, "fn": 50},
    ])
    assert result["verdict"] == "review"
    assert result["four_fifths_ratio"] < 0.8
    assert result["false_positive_rate_gap"] > 0.02
    assert any("cohort_b" in f for f in result["findings"])


def test_fairness_audit_passes_balanced_counts_and_validates():
    result = fairness_audit(groups=[
        {"group": "a", "tp": 90, "fp": 20, "tn": 880, "fn": 10},
        {"group": "b", "tp": 91, "fp": 21, "tn": 879, "fn": 9},
    ])
    assert result["verdict"] == "pass"
    with pytest.raises(ValueError):
        fairness_audit(groups=[{"group": "only", "tp": 1, "fp": 0,
                                "tn": 1, "fn": 0}])
    with pytest.raises(ValueError):
        fairness_audit(groups=[
            {"group": "a", "tp": -1, "fp": 0, "tn": 1, "fn": 0},
            {"group": "b", "tp": 1, "fp": 0, "tn": 1, "fn": 0}])


def test_fairness_audit_api():
    r = client.post("/api/v1/models/isolation-forest/fairness-audit",
                    json={"sample_size": 2000, "seed": 7})
    assert r.status_code == 200
    assert r.json()["simulation"] is True
    assert client.post("/api/v1/models/nope/fairness-audit",
                       json={}).status_code == 404


# --- shift handover ---------------------------------------------------------
def test_shift_handover_report_contents(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    store.save_decision("TXN-1", "ACC-1", 90000, 95, "BLOCK", [])
    store.save_decision("TXN-2", "ACC-1", 80000, 70, "HOLD", [])
    store.save_decision("TXN-3", "ACC-2", 1000, 10, "ALLOW", [])
    store.create_case(title="Ring review", account_id="ACC-1",
                      priority="P1", tenant_id="default-bank")
    report = shift_handover_report(store, "default-bank", shift="night",
                                   outgoing="Asha", incoming="Ravi")
    assert report["queue"]["open"] == 2
    assert report["queue"]["p1_open"] == 1
    assert report["open_case_count"] == 1
    assert report["watchlist"][0] == {"account_id": "ACC-1",
                                      "open_alerts": 2}
    assert report["decision_mix_recent_100"]["BLOCK"] == 1
    assert report["next_actions"]
    assert "SOC Shift Handover" in report["markdown"]
    assert "Asha" in report["markdown"] and "Ravi" in report["markdown"]
    assert len(report["checksum"]) == 64


def test_shift_handover_empty_queue_and_tenant_isolation(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    store.save_decision("TXN-1", "ACC-1", 90000, 95, "BLOCK", [],
                        tenant_id="other-bank")
    report = shift_handover_report(store, "default-bank")
    assert report["queue"]["open"] == 0
    assert report["watchlist"] == []
    assert "Queue is clear" in report["next_actions"][0]


def test_shift_handover_api_json_and_markdown():
    r = client.get("/api/v1/analyst/shift-handover",
                   params={"shift": "morning", "outgoing": "Asha",
                           "incoming": "Ravi"})
    assert r.status_code == 200
    body = r.json()
    assert body["shift"] == "morning" and body["outgoing"] == "Asha"
    assert "next_actions" in body and "markdown" in body
    md = client.get("/api/v1/analyst/shift-handover",
                    params={"format": "markdown"})
    assert md.status_code == 200
    assert "SOC Shift Handover" in md.text
    assert client.get("/api/v1/analyst/shift-handover",
                      params={"format": "pdf"}).status_code == 422


def test_dashboard_and_notes_level3():
    page = client.get("/").text
    assert "v2.0.0" in page and "Phase 5 Upgrade Level 3" in page
    assert "Schema registry" in page and "Fairness audit" in page
    assert "shift handover" in page.lower()
    notes = (ROOT / "RELEASE_NOTES_v1.6.0.md").read_text()
    assert "Phase 5 Upgrade Level 3" in notes
    assert "not production banking" in notes
