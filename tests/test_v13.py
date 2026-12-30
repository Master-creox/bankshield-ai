"""v1.3.0 Phase 5 tests: streaming, fraud rings, risk journey, ML registry."""
from datetime import datetime, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from app.graph import MuleGraph
from app.main import app
from app.phase5 import ModelRegistry, StreamBroker, fraud_rings, risk_journey
client=TestClient(app); ROOT=Path(__file__).resolve().parent.parent

def test_version_phase5():
    h=client.get("/api/v1/health").json()
    assert h["version"]=="2.0.0" and h["phase"]=="professional-frontend-8-layers"
    info=client.get("/api/v1/release/info").json()
    assert info["version"]=="2.0.0" and info["release"]=="Professional Frontend Upgrade — 8 Layers"
    assert "docs/phase5.md" in info["docs"]
    assert info["package"]["published_to_pypi"] is False

def test_stream_broker_offsets_lag_commit():
    b=StreamBroker(partitions=3)
    r=b.publish("transactions","ACC-1",{"amount":100})
    assert r["offset"]==0 and 0<=r["partition"]<3
    polled=b.poll("transactions","soc")
    assert polled["count"]==1 and polled["lag"]==1 and polled["simulation"] is True
    assert b.commit("transactions","soc")["lag"]==0
    assert b.poll("transactions","soc")["count"]==0

def test_stream_simulate_and_endpoints():
    r=client.post("/api/v1/stream/simulate?count=30")
    assert r.status_code==200,r.text
    body=r.json(); assert body["published"]==30 and body["blocked"]==6 and body["allowed"]==24
    status=client.get("/api/v1/stream/status").json()
    assert status["simulation"] is True and "transactions" in status["topics"]
    assert "no real Kafka" in client.get("/api/v1/stream/poll").json()["note"]

def test_fraud_rings_clustering():
    g=MuleGraph(); now=datetime.now(timezone.utc)
    for src in ("V1","V2","V3","V4"): g.record(src,"MULE",50000,now,device="dev-shared",ip="203.0.113.9")
    g.record("MULE","OUT",180000,now,device="dev-shared")
    result=fraud_rings(g)
    assert result["ring_count"]>=1
    ring=result["rings"][0]
    assert ring["size"]>=5 and "MULE" in ring["members"]
    assert ring["risk_score"]>0 and "not proof" in ring["explanation"]
    r=client.get("/api/v1/graph/fraud-rings"); assert r.status_code==200
    assert r.json()["method"]=="union-find graph clustering"

def test_risk_journey_timeline():
    decisions=[{"account_id":"ACC-9","decision":"ALLOW","score":10,"created_at":"2026-12-30T01:00:00"},
               {"from_account":"ACC-9","decision":"BLOCK","score":95,"created_at":"2026-12-30T02:00:00"}]
    alerts=[{"account_id":"ACC-9","status":"OPEN","score":95,"created_at":"2026-12-30T02:01:00","title":"blocked"}]
    j=risk_journey("ACC-9",decisions,alerts)
    assert j["event_count"]==3 and j["peak_risk"]==95 and j["trend"]=="rising"
    r=client.get("/api/v1/customers/ACC-9/risk-journey")
    assert r.status_code==200 and r.json()["account_id"]=="ACC-9"

def test_model_registry_champion_challenger_drift():
    reg=ModelRegistry(); comp=reg.compare("isolation-forest")
    assert comp["champion"]["version"]=="1.0.0"
    assert comp["challenger"]["version"]=="1.1.0"
    assert comp["challenger_delta"]["f1"]>0
    assert reg.drift("isolation-forest",0.80)["drift_detected"] is True
    promoted=reg.promote("isolation-forest","1.1.0")
    assert promoted["stage"]=="champion"
    assert reg.compare("isolation-forest")["champion"]["version"]=="1.1.0"

def test_model_registry_endpoints():
    r=client.get("/api/v1/models/registry"); assert r.status_code==200
    assert r.json()["simulation"] is True
    comp=client.get("/api/v1/models/isolation-forest/compare").json()
    assert comp["champion"] and "synthetic" in comp["note"]
    drift=client.get("/api/v1/models/isolation-forest/drift?current_f1=0.80").json()
    assert drift["drift_detected"] is True
    assert client.get("/api/v1/models/nope/compare").status_code==404

def test_dashboard_phase5_and_docs():
    page=client.get("/").text
    assert "v2.0.0" in page and "Phase 5" in page and "Fraud ring" in page
    doc=(ROOT/"docs/phase5.md").read_text()
    assert "Kafka-like" in doc and "synthetic" in doc.lower()
    notes=(ROOT/"RELEASE_NOTES_v1.3.0.md").read_text()
    assert "Phase 5" in notes and "synthetic" in notes.lower()
