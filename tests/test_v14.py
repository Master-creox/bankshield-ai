"""v1.4.0 Phase 5 Upgrade 1 tests (carried into v2.0.0): backpressure/dead-letter simulation,
fraud-ring visualization data, model A/B test, alert correlation."""
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.graph import MuleGraph
from app.main import app
from app.phase5 import ModelRegistry
from app.phase5_upgrade import (BackpressureStream, ab_assignment,
                                ab_test_simulation, correlate_alerts,
                                fraud_ring_visualization)

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent


def test_version_phase5_upgrade1():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0" and h["phase"] == "professional-frontend-8-layers"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "2.0.0"
    assert info["release"] == "Professional Frontend Upgrade — 8 Layers"
    assert "docs/phase5-upgrade-1.md" in info["docs"]
    assert info["package"]["published_to_pypi"] is False


def test_backpressure_reject_policy_never_silent_drop():
    stream = BackpressureStream(capacity=3, policy="reject")
    results = [stream.publish(f"ACC-{i}", {"amount": 100})
               for i in range(5)]
    assert [r["accepted"] for r in results] == [True, True, True,
                                                 False, False]
    assert results[-1]["pressure_level"] == "critical"
    assert "retry later" in results[-1]["reason"]
    status = stream.status()
    assert status["metrics"]["rejected_backpressure"] == 2
    assert status["metrics"]["dropped_oldest"] == 0
    assert status["simulation"] is True


def test_backpressure_drop_oldest_counted():
    stream = BackpressureStream(capacity=2, policy="drop_oldest")
    stream.publish("A", {"amount": 1})
    stream.publish("B", {"amount": 2})
    result = stream.publish("C", {"amount": 3})
    assert result["accepted"] is True and result["dropped_oldest_id"]
    assert stream.status()["metrics"]["dropped_oldest"] == 1
    with pytest.raises(ValueError):
        BackpressureStream(policy="explode")


def test_poison_record_retries_then_dead_letter_and_replay():
    stream = BackpressureStream(capacity=10, max_attempts=3)
    stream.publish("ACC-1", {"amount": 500})
    stream.publish("ACC-2", {"poison": True})
    stream.publish("ACC-3", {})  # missing amount = schema violation
    for _ in range(4):
        stream.process(10)
    dlq = stream.dead_letters()
    assert dlq["count"] == 2
    assert all(d["attempts"] == 3 for d in dlq["dead_letters"])
    assert all(d["failure_reason"] for d in dlq["dead_letters"])
    replay = stream.replay_dead_letters(fix_poison=True)
    assert replay["replayed"] == 2 and replay["still_dead"] == []
    done = stream.process(10)
    assert done["processed"] == 2
    assert stream.dead_letters()["count"] == 0


def test_backpressure_simulate_and_endpoints():
    stream = BackpressureStream(capacity=50, policy="reject")
    result = stream.simulate(count=120, consumer_rate=40, poison_every=17)
    assert result["published"] == 120
    assert result["accepted"] + result["rejected_backpressure"] == 120
    assert result["rejected_backpressure"] > 0  # burst > capacity
    assert result["peak_pressure"]["pressure_level"] == "critical"
    assert result["dead_lettered_total"] >= 1
    r = client.post("/api/v1/stream/backpressure/simulate"
                    "?count=60&consumer_rate=30&poison_every=10")
    assert r.status_code == 200, r.text
    assert r.json()["simulation"] is True
    status = client.get("/api/v1/stream/backpressure/status").json()
    assert "no real Kafka" in status["note"]
    dlq = client.get("/api/v1/stream/dead-letter").json()
    assert dlq["count"] >= 1
    replay = client.post("/api/v1/stream/dead-letter/replay").json()
    assert replay["replayed"] >= 1


def test_fraud_ring_visualization_data():
    graph = MuleGraph()
    now = datetime.now(timezone.utc)
    for src in ("V1", "V2", "V3", "V4"):
        graph.record(src, "MULE", 50000, now,
                     device="dev-shared", ip="203.0.113.9")
    graph.record("MULE", "OUT", 180000, now, device="dev-shared")
    viz = fraud_ring_visualization(graph)
    assert viz["svg_ready"] is True and viz["ring_count"] >= 1
    assert viz["node_count"] >= 5 and viz["edge_count"] >= 5
    node = next(n for n in viz["nodes"] if n["id"] == "MULE")
    assert node["ring_id"] == "RING-1" and node["size"] >= 10
    assert isinstance(node["x"], float) and isinstance(node["y"], float)
    types = {e["type"] for e in viz["edges"]}
    assert "transfer" in types and "shared_device" in types
    assert "not proof" in viz["note"]
    # deterministic layout: same input, same coordinates
    again = fraud_ring_visualization(graph)
    assert [(n["id"], n["x"], n["y"]) for n in viz["nodes"]] == \
           [(n["id"], n["x"], n["y"]) for n in again["nodes"]]
    r = client.get("/api/v1/graph/fraud-rings/visualization")
    assert r.status_code == 200 and r.json()["svg_ready"] is True


def test_ab_assignment_stable_and_split():
    assert ab_assignment("ACC-1", 0.2) == ab_assignment("ACC-1", 0.2)
    variants = [ab_assignment(f"ACC-{i}", 0.2) for i in range(1000)]
    share = variants.count("challenger") / len(variants)
    assert 0.12 < share < 0.28
    with pytest.raises(ValueError):
        ab_assignment("ACC-1", 1.5)


def test_ab_test_simulation_honest_no_auto_promote():
    registry = ModelRegistry()
    result = ab_test_simulation(registry, "isolation-forest",
                                sample_size=1000, challenger_traffic=0.3)
    assert result["simulation"] is True
    assert result["auto_promoted"] is False
    assert "no real traffic" in result["note"]
    total = sum(v["assigned"] for v in result["variants"].values())
    assert total == 1000
    for variant in result["variants"].values():
        assert 0 <= variant["f1"] <= 1
        assert variant["version"] in ("1.0.0", "1.1.0")
    small = ab_test_simulation(registry, "isolation-forest",
                               sample_size=20, challenger_traffic=0.5)
    assert small["winner"] is None
    assert "inconclusive" in small["recommendation"]
    assert ab_test_simulation(registry, "nope") is None


def test_ab_test_endpoint():
    r = client.post("/api/v1/models/isolation-forest/ab-test",
                    json={"sample_size": 500, "challenger_traffic": 0.3})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["auto_promoted"] is False and body["sample_size"] == 500
    assert client.post("/api/v1/models/nope/ab-test",
                       json={}).status_code == 404
    bad = client.post("/api/v1/models/isolation-forest/ab-test",
                      json={"challenger_traffic": 1.5})
    assert bad.status_code == 422


def _alert(alert_id, account, alert_type="TRANSACTION_RISK",
           severity="CRITICAL", ts="2026-12-30T10:00:00+00:00"):
    return {"id": alert_id, "account_id": account, "type": alert_type,
            "severity": severity, "status": "OPEN", "ts": ts}


def test_alert_correlation_same_account_and_burst():
    alerts = [
        _alert(1, "ACC-9", ts="2026-12-30T10:00:00+00:00"),
        _alert(2, "ACC-9", "LOGIN_RISK", "HIGH",
               "2026-12-30T10:10:00+00:00"),
        _alert(3, "ACC-9", ts="2026-12-30T10:20:00+00:00"),
        _alert(4, "ACC-1", "CREDENTIAL_STUFFING", "HIGH",
               "2026-12-30T10:05:00+00:00"),
        _alert(5, "ACC-2", "CREDENTIAL_STUFFING", "HIGH",
               "2026-12-30T10:06:00+00:00"),
        _alert(6, "ACC-3", "CREDENTIAL_STUFFING", "CRITICAL",
               "2026-12-30T10:07:00+00:00"),
        _alert(7, "ACC-LONELY", "LOW_SIGNAL", "LOW",
               "2026-12-30T12:00:00+00:00"),
    ]
    result = correlate_alerts(alerts, window_minutes=60)
    kinds = {c["kind"] for c in result["clusters"]}
    assert kinds == {"same_account", "type_burst"}
    account_cluster = next(c for c in result["clusters"]
                           if c["kind"] == "same_account")
    assert account_cluster["account_id"] == "ACC-9"
    assert account_cluster["alert_count"] == 3
    assert account_cluster["within_window"] is True
    assert account_cluster["correlation_score"] > 50
    burst = next(c for c in result["clusters"]
                 if c["kind"] == "type_burst")
    assert burst["account_count"] == 3
    assert "coordinated" in burst["hypothesis"]
    assert result["alerts_uncorrelated"] == 1
    assert "not proof" in result["note"]
    empty = correlate_alerts([])
    assert empty["cluster_count"] == 0 and empty["alerts_total"] == 0


def test_alert_correlation_endpoint_and_dashboard_docs():
    r = client.get("/api/v1/alerts/correlation?window_minutes=60")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["method"].startswith("same-account")
    assert body["data"] == "synthetic only"
    page = client.get("/").text
    assert "v2.0.0" in page and "Phase 5 Upgrade Level 2" in page
    assert "backpressure" in page.lower()
    assert "dead-letter" in page.lower()
    assert "alert correlation" in page.lower()
    doc = (ROOT / "docs/phase5-upgrade-1.md").read_text()
    assert "backpressure" in doc.lower() and "synthetic" in doc.lower()
    notes = (ROOT / "RELEASE_NOTES_v1.5.0.md").read_text()
    assert "Phase 5 Upgrade Level 2" in notes
    assert "synthetic" in notes.lower()
