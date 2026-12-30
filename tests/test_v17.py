"""v1.7.0 Phase 5 Upgrade Level 4 tests: stream windowing/aggregation,
fraud-ring risk forecasting, model monitoring, incident timeline."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.graph import MuleGraph
from app.main import app
from app.phase5 import ModelRegistry
from app.phase5_level4 import (WindowStream, forecast_series,
                               fraud_ring_forecast, incident_timeline,
                               model_monitoring, window_aggregate)
from app.store import Store

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent
BASE = datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp()


def _events():
    return [
        {"key": "ACC-1", "amount": 1000, "risk_score": 10,
         "decision": "ALLOW", "channel": "upi", "timestamp": BASE + 10},
        {"key": "ACC-1", "amount": 95000, "risk_score": 92,
         "decision": "BLOCK", "channel": "upi", "timestamp": BASE + 70},
        {"key": "ACC-1", "amount": 2000, "risk_score": 20,
         "decision": "ALLOW", "channel": "imps", "timestamp": BASE + 400},
        {"key": "ACC-2", "amount": 500, "risk_score": 5,
         "decision": "ALLOW", "channel": "card", "timestamp": BASE + 30},
    ]


def test_version_phase5_upgrade_level4():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0"
    assert h["phase"] == "professional-frontend-8-layers"
    info = client.get("/api/v1/release/info").json()
    assert info["version"] == "2.0.0"
    assert info["release"] == "Professional Frontend Upgrade — 8 Layers"
    assert "docs/phase5-upgrade-level-4.md" in info["docs"]
    assert info["package"]["published_to_pypi"] is False


# --- windowing -------------------------------------------------------------
def test_tumbling_windows_aggregate_per_key():
    result = window_aggregate(_events(), "tumbling", window_seconds=300)
    assert result["events_in"] == 4
    assert result["late_events"] == 0
    acc1 = [w for w in result["windows"] if w["key"] == "ACC-1"]
    assert len(acc1) == 2
    first = acc1[0]
    assert first["count"] == 2 and first["blocked"] == 1
    assert first["amount_sum_inr"] == 96000
    assert first["risk_max"] == 92
    assert result["checksum"]


def test_hopping_windows_overlap():
    result = window_aggregate(_events(), "hopping", window_seconds=300,
                              hop_seconds=100)
    acc1 = [w for w in result["windows"] if w["key"] == "ACC-1"]
    # Overlapping windows: the blocked event lands in several windows.
    assert sum(w["blocked"] for w in acc1) >= 2
    with pytest.raises(ValueError):
        window_aggregate(_events(), "hopping", window_seconds=100,
                         hop_seconds=200)


def test_session_windows_split_on_gap():
    result = window_aggregate(_events(), "session", gap_seconds=120)
    acc1 = [w for w in result["windows"] if w["key"] == "ACC-1"]
    assert len(acc1) == 2  # 10s+70s one session, 400s a new session
    assert acc1[0]["count"] == 2


def test_late_events_counted_never_silently_merged():
    result = window_aggregate(_events(), "tumbling", window_seconds=300,
                              allowed_lateness_seconds=60,
                              watermark=BASE + 400)
    # cutoff = BASE+340: three events are late, one on time.
    assert result["late_events"] == 3
    assert result["events_aggregated"] == 1
    assert set(result["late_event_keys"]) == {"ACC-1", "ACC-2"}


def test_window_validation_errors():
    with pytest.raises(ValueError):
        window_aggregate([], "tumbling")
    with pytest.raises(ValueError):
        window_aggregate(_events(), "sliding")
    with pytest.raises(ValueError):
        window_aggregate([{"key": "A", "amount": "x"}], "tumbling")
    with pytest.raises(ValueError):
        window_aggregate([{"key": "A", "risk_score": 101}], "tumbling")


def test_window_stream_ingest_capacity_and_simulate():
    stream = WindowStream(capacity=5)
    out = stream.ingest(_events())
    assert out["accepted"] == 4
    out = stream.ingest(_events())
    assert out["accepted"] == 1 and out["rejected_capacity"] == 3
    assert stream.status()["buffered_events"] == 5
    agg = stream.aggregate(window_type="tumbling", window_seconds=300)
    assert agg["events_in"] == 5
    sim = WindowStream().simulate(count=60)
    assert sim["simulated_events"] == 60
    assert sim["tumbling_5m"]["window_count"] >= 1


def test_windows_api_endpoints():
    r = client.post("/api/v1/stream/windows/aggregate",
                    json={"events": _events(), "window_type": "tumbling",
                          "window_seconds": 300})
    assert r.status_code == 200
    assert r.json()["window_count"] >= 2
    r = client.post("/api/v1/stream/windows/aggregate",
                    json={"events": _events(), "window_type": "bogus"})
    assert r.status_code == 422
    r = client.post("/api/v1/stream/windows/simulate?count=30")
    assert r.status_code == 200
    assert client.get("/api/v1/stream/windows/status").json()[
        "buffered_events"] >= 30


# --- forecasting -----------------------------------------------------------
def test_forecast_series_trend_and_clamp():
    fc = forecast_series([10, 20, 30, 40], horizon=2, clamp=(0, 100))
    assert fc["slope_per_window"] == 10
    assert fc["forecast"] == [50, 60]
    assert fc["confidence"] in ("medium", "high")
    capped = forecast_series([90, 95, 99], horizon=3, clamp=(0, 100))
    assert max(capped["forecast"]) <= 100
    single = forecast_series([42], horizon=1)
    assert single["forecast"] == [42]
    assert single["confidence"] == "low"
    with pytest.raises(ValueError):
        forecast_series([], horizon=1)
    with pytest.raises(ValueError):
        forecast_series([1, 2], horizon=99)


def _ring_graph():
    graph = MuleGraph()
    start = datetime(2026, 12, 30, tzinfo=timezone.utc)
    # Ring grows: A->B->C early, D and E join later, shared device.
    graph.record("A", "B", 50000, start, device="DEV-1", ip="1.1.1.1")
    graph.record("B", "C", 48000, start + timedelta(minutes=10),
                 device="DEV-1", ip="1.1.1.1")
    graph.record("C", "A", 46000, start + timedelta(minutes=20),
                 device="DEV-1", ip="1.1.1.1")
    graph.record("D", "A", 90000, start + timedelta(hours=5),
                 device="DEV-1", ip="1.1.1.1")
    graph.record("E", "D", 88000, start + timedelta(hours=6),
                 device="DEV-1", ip="1.1.1.1")
    graph.record("C", "E", 85000, start + timedelta(hours=7),
                 device="DEV-1", ip="1.1.1.1")
    return graph


def test_fraud_ring_forecast_growing_ring():
    result = fraud_ring_forecast(_ring_graph(), windows=4, horizon=2)
    assert result["ring_count"] >= 1
    fc = result["forecasts"][0]
    assert fc["current_size"] == 5
    assert fc["size_forecast"]["forecast"]
    assert fc["risk_forecast"]["forecast"]
    assert max(fc["risk_forecast"]["forecast"]) <= 100
    assert "not a prediction" in result["note"]


def test_fraud_ring_forecast_empty_graph_and_api():
    assert fraud_ring_forecast(MuleGraph())["ring_count"] == 0
    r = client.get("/api/v1/graph/fraud-rings/forecast?horizon=2")
    assert r.status_code == 200
    assert "forecasts" in r.json()
    r = client.get("/api/v1/graph/fraud-rings/forecast?horizon=99")
    assert r.status_code == 422


# --- model monitoring ------------------------------------------------------
def test_model_monitoring_health_and_alerts():
    result = model_monitoring(ModelRegistry(), points=24)
    assert result["model_count"] == 2
    by_name = {m["name"]: m for m in result["models"]}
    # graph-risk has the larger seeded drift: degraded + alert raised.
    assert by_name["graph-risk"]["health"] == "degraded"
    assert by_name["graph-risk"]["f1_drop"] >= 0.05
    assert any(a["model"] == "graph-risk"
               for a in result["monitoring_alerts"])
    assert "nothing auto-retrains" in result["note"]
    assert len(by_name["isolation-forest"]["series"]) == 24
    with pytest.raises(ValueError):
        model_monitoring(ModelRegistry(), points=1)


def test_model_monitoring_deterministic_and_api():
    a = model_monitoring(ModelRegistry(), seed=7)
    b = model_monitoring(ModelRegistry(), seed=7)
    assert a["checksum"] == b["checksum"]
    r = client.get("/api/v1/models/monitoring?points=12")
    assert r.status_code == 200
    body = r.json()
    assert body["model_count"] == 2
    assert body["prototype_traffic"]["tenant_id"] == "default-bank"


# --- incident timeline -----------------------------------------------------
def _seeded_store():
    store = Store(":memory:")
    store.save_decision("TXN-1", "ACC-9", 95000, 92, "BLOCK",
                        [{"rule": "velocity"}], tenant_id="bank-a")
    store.save_decision("TXN-2", "ACC-9", 1000, 10, "ALLOW",
                        [], tenant_id="bank-a")
    store.save_decision("TXN-3", "ACC-OTHER", 99000, 95, "BLOCK",
                        [{"rule": "velocity"}], tenant_id="bank-b")
    alert = store.alerts(tenant_id="bank-a")[0]
    store.alert_action(alert["id"], "assign", actor="analyst-1",
                       tenant_id="bank-a")
    store.alert_action(alert["id"], "note", actor="analyst-1",
                       note="called customer (synthetic)",
                       tenant_id="bank-a")
    case = store.create_case("Ring review", account_id="ACC-9",
                             alert_ids=[alert["id"]], actor="analyst-1",
                             tenant_id="bank-a")
    store.alert_action(alert["id"], "freeze", actor="analyst-1",
                       tenant_id="bank-a")
    return store, alert, case


def test_incident_timeline_reconstruction():
    store, alert, case = _seeded_store()
    tl = incident_timeline(store, "bank-a", account_id="ACC-9")
    assert tl["event_count"] >= 5
    kinds = {e["kind"] for e in tl["events"]}
    assert {"decision", "alert", "case_create"} <= kinds
    phases = tl["phases"]
    assert phases.get("detection", 0) >= 1
    assert phases.get("containment", 0) >= 1  # freeze
    stamps = [e["timestamp"] for e in tl["events"]]
    assert stamps == sorted(stamps)
    assert tl["checksum"]
    assert "synthetic" in tl["markdown"].lower()
    # Tenant isolation: bank-b's blocked decision never leaks in.
    assert all(e["account_id"] in ("ACC-9", None)
               for e in tl["events"])


def test_incident_timeline_case_scope_and_missing_case():
    store, alert, case = _seeded_store()
    tl = incident_timeline(store, "bank-a", case_id=case["id"])
    assert tl["case_id"] == case["id"]
    assert any(e["kind"] == "case_create" for e in tl["events"])
    with pytest.raises(ValueError):
        incident_timeline(store, "bank-a", case_id=99999)
    with pytest.raises(ValueError):
        incident_timeline(store, "bank-b", case_id=case["id"])


def test_incident_timeline_api():
    r = client.get("/api/v1/incident/timeline")
    assert r.status_code == 200
    assert "events" in r.json()
    r = client.get("/api/v1/incident/timeline?format=markdown")
    assert r.status_code == 200
    assert "Incident timeline" in r.text
    r = client.get("/api/v1/incident/timeline?case_id=99999")
    assert r.status_code == 404
    r = client.get("/api/v1/incident/timeline?format=bogus")
    assert r.status_code == 422


def test_dashboard_and_notes_level4():
    page = client.get("/").text
    assert "v2.0.0" in page
    assert "Phase 5 Upgrade Level 4" in page
    assert "Stream windowing" in page
    assert "Incident timeline" in page or "incident timeline" in page
    notes = (ROOT / "RELEASE_NOTES_v1.7.0.md").read_text()
    assert "Phase 5 Upgrade Level 4" in notes
    assert "not published to pypi" in notes.lower()
