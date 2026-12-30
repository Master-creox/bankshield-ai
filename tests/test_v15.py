"""v1.5.0 Phase 5 Upgrade Level 2 tests (carried into v2.0.0): exactly-once stream simulation,
fraud-ring case linking, SHAP-like explainability, SLA escalation."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.graph import MuleGraph
from app.main import app
from app.phase5_level2 import (ExactlyOnceStream, explain_features,
                               ring_case_link_plan, sla_escalation_plan)
from app.store import Store

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


def test_version_phase5_upgrade_level2():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0"
    assert h["phase"] == "professional-frontend-8-layers"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "2.0.0"
    assert info["release"] == "Professional Frontend Upgrade — 8 Layers"
    assert "docs/phase5-upgrade-level-2.md" in info["docs"]
    assert info["package"]["published_to_pypi"] is False


def test_idempotent_producer_suppresses_retries():
    stream = ExactlyOnceStream()
    first = stream.publish("prod-1", 7, "ACC-1", {"amount": 100})
    retry = stream.publish("prod-1", 7, "ACC-1", {"amount": 100})
    other = stream.publish("prod-2", 7, "ACC-1", {"amount": 100})
    assert first["stored"] is True and retry["duplicate"] is True
    assert other["stored"] is True  # sequence is per-producer
    assert stream.status()["metrics"][
        "producer_duplicates_suppressed"] == 1
    with pytest.raises(ValueError):
        stream.publish("prod-1", -1, "ACC-1", {})


def test_consumer_replay_never_applies_twice():
    stream = ExactlyOnceStream()
    for i in range(10):
        stream.publish("p", i, "ACC-1", {"amount": i})
    first = stream.process()
    replay = stream.process(redeliver=True)
    assert first["applied_count"] == 10
    assert replay["applied_count"] == 0
    assert replay["duplicates_suppressed"] == 10
    assert replay["exactly_once_holds"] is True
    assert stream.status()["applied_records"] == 10


def test_exactly_once_simulation_holds_under_retries_and_replay():
    result = ExactlyOnceStream().simulate(count=40, duplicate_every=4)
    assert result["exactly_once_holds"] is True
    assert result["total_applied"] == 40
    assert result["replay_applied"] == 0
    assert result["producer_retries"] == 10
    assert result["simulation"] is True


def test_exactly_once_api():
    r = client.post("/api/v1/stream/exactly-once/simulate",
                    params={"count": 20, "duplicate_every": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["exactly_once_holds"] is True
    status = client.get("/api/v1/stream/exactly-once/status").json()
    assert status["exactly_once_holds"] is True
    assert status["simulation"] is True


def _ring_graph():
    graph = MuleGraph()
    for src, dst, amount in [("MULE-A", "MULE-B", 90000),
                             ("MULE-B", "MULE-C", 85000),
                             ("MULE-C", "MULE-A", 80000)]:
        graph.record(src, dst, amount, datetime.now(timezone.utc),
                     device="DEV-SHARED", ip="10.0.0.9")
    return graph


def test_ring_case_link_plan_matches_open_alerts():
    alerts = [{"id": 1, "account_id": "MULE-A", "status": "OPEN"},
              {"id": 2, "account_id": "MULE-B", "status": "RELEASED"},
              {"id": 3, "account_id": "OTHER", "status": "OPEN"}]
    plan = ring_case_link_plan(_ring_graph(), alerts, [])
    assert plan["ring_count"] == 1
    item = plan["plan"][0]
    assert item["matching_open_alert_ids"] == [1]
    assert item["action"] == "create_case"
    assert plan["dry_run"] is True


def test_ring_case_linking_apply_is_idempotent(tmp_path):
    from app.phase5_level2 import apply_ring_case_links
    store = Store(str(tmp_path / "t.db"))
    store.save_decision("TXN-1", "MULE-A", 90000, 95, "BLOCK", [])
    first = apply_ring_case_links(store, _ring_graph(), "default-bank")
    second = apply_ring_case_links(store, _ring_graph(), "default-bank")
    assert first["created_count"] == 1
    assert first["created"][0]["linked_alerts"] == 1
    assert second["created_count"] == 0
    assert second["skipped_count"] == 1
    assert len(store.cases(tenant_id="default-bank")) == 1


def test_ring_case_links_api_dry_run():
    r = client.get("/api/v1/graph/fraud-rings/case-links")
    assert r.status_code == 200
    assert r.json()["dry_run"] is True


def test_shap_like_additivity_and_drivers():
    result = explain_features()
    assert result["additivity_holds"] is True
    assert abs(result["baseline_score"] + result["contribution_sum"]
               - result["unclamped_score"]) < 0.01
    top = result["contributions"][0]
    assert top["feature"] == "amount_vs_profile"
    assert top["direction"] == "increases_risk"
    assert result["simulation"] is True
    assert "not a real SHAP" in result["note"]


def test_shap_like_rejects_unknown_and_out_of_range():
    with pytest.raises(ValueError):
        explain_features({"made_up_signal": 0.5})
    with pytest.raises(ValueError):
        explain_features({"velocity_1h": 1.5})
    calm = explain_features({name: 0.0 for name in
                             ("amount_vs_profile", "velocity_1h",
                              "new_beneficiary", "device_change",
                              "geo_distance", "channel_risk")})
    assert calm["decision_band"] == "ALLOW"


def test_explain_api():
    r = client.post("/api/v1/models/isolation-forest/explain",
                    json={"features": {"velocity_1h": 1.0}})
    assert r.status_code == 200
    assert r.json()["additivity_holds"] is True
    assert client.post("/api/v1/models/nope/explain",
                       json={"features": {}}).status_code == 404
    assert client.post("/api/v1/models/isolation-forest/explain",
                       json={"features": {"bad": 1}}).status_code == 422


def _alert(alert_id, minutes_to_due, priority="P2", assignee="analyst",
           escalations=0, status="OPEN"):
    due = datetime.now(timezone.utc) + timedelta(minutes=minutes_to_due)
    return {"id": alert_id, "account_id": f"ACC-{alert_id}",
            "status": status, "priority": priority,
            "sla_due": due.isoformat(), "assignee": assignee,
            "escalations": escalations}


def test_sla_plan_ladder_near_breach_and_unassigned():
    now = datetime.now(timezone.utc)
    alerts = [_alert(1, -10),                 # breached -> analyst
              _alert(2, -45),                 # breached -> soc_lead
              _alert(3, -45, priority="P1"),  # P1 -> duty_manager
              _alert(4, 10),                  # near breach nudge
              _alert(5, 120, priority="P1", assignee=None),
              _alert(6, -200, escalations=3),  # capped, report only
              _alert(7, -200, status="RELEASED")]  # terminal ignored
    plan = sla_escalation_plan(alerts, now=now)
    by_id = {}
    for action in plan["actions"]:
        by_id.setdefault(action["alert_id"], []).append(action)
    assert by_id[1][0]["escalate_to"] == "analyst"
    assert by_id[2][0]["escalate_to"] == "soc_lead"
    assert by_id[3][0]["escalate_to"] == "duty_manager"
    assert by_id[4][0]["action"] == "nudge_assignee"
    assert by_id[5][0]["action"] == "assign_immediately"
    assert by_id[6][0]["action"] == "report_only_max_escalations"
    assert 7 not in by_id
    assert plan["dry_run"] is True


def test_sla_run_applies_only_breached(tmp_path):
    from app.phase5_level2 import run_sla_escalations
    store = Store(str(tmp_path / "t.db"))
    store.save_decision("TXN-1", "ACC-1", 90000, 95, "BLOCK", [])
    alert = store.alerts(tenant_id="default-bank")[0]
    # Force breach by evaluating two hours in the future.
    future = datetime.now(timezone.utc) + timedelta(hours=2)
    result = run_sla_escalations(store, "default-bank", now=future)
    assert result["applied_count"] == 1
    assert result["applied"][0]["alert_id"] == alert["id"]
    updated = store.alert_detail(alert["id"], "default-bank")
    assert updated["escalations"] == 1
    assert updated["priority"] == "P1"


def test_sla_api_plan_and_dashboard_and_notes():
    r = client.get("/api/v1/analyst/sla-escalations")
    assert r.status_code == 200 and r.json()["dry_run"] is True
    page = client.get("/").text
    assert "v2.0.0" in page and "Phase 5 Upgrade Level 2" in page
    assert "Exactly-once" in page and "SLA escalation" in page
    notes = (ROOT / "RELEASE_NOTES_v1.5.0.md").read_text()
    assert "Phase 5 Upgrade Level 2" in notes
    assert "not production banking" in notes
