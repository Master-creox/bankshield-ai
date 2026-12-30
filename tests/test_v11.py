"""v1.1.0 analyst workflow tests (carried into v2.0.0): bulk actions, saved filters,
export scheduling simulation, i18n, accessibility."""
import uuid

from fastapi.testclient import TestClient

from app.main import app
from app.workflow import alert_matches, clean_criteria, labels, next_run

client = TestClient(app)


def tenant():
    return {"X-Tenant-Id": f"t-{uuid.uuid4().hex[:10]}"}


def make_alerts(headers, n=3):
    ids = []
    for i in range(n):
        r = client.post("/api/v1/transactions/score", headers=headers, json={
            "transaction_id": f"TXN-V11-{uuid.uuid4().hex[:8]}",
            "from_account": "ACC-V11", "to_account": f"MULE-{i}",
            "amount": 90000, "channel": "upi",
            "beneficiary_added_minutes_ago": 5,
            "sim_changed_hours_ago": 2})
        assert r.status_code == 200, r.text
    alerts = client.get("/api/v1/alerts", headers=headers).json()
    ids = [a["id"] for a in alerts]
    assert len(ids) >= n, alerts
    return ids


def test_version_phase():
    h = client.get("/api/v1/health").json()
    assert h["version"] == "2.0.0" and h["phase"] == "professional-frontend-8-layers"
    assert h["prototype"] is True and h["data"] == "synthetic only"


def test_bulk_assign_and_partial_failure():
    headers = tenant()
    ids = make_alerts(headers, 3)
    r = client.post("/api/v1/alerts/bulk-action", headers=headers, json={
        "alert_ids": ids + [999999, ids[0]], "action": "assign",
        "actor": "analyst-a", "assignee": "analyst-b"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["succeeded"] == len(ids) and body["failed"] == 1
    assert len(body["results"]) == len(ids) + 1  # deduped
    alerts = client.get("/api/v1/alerts?assignee=analyst-b",
                        headers=headers).json()
    assert len(alerts) == len(ids)


def test_bulk_terminal_and_unknown_action():
    headers = tenant()
    ids = make_alerts(headers, 2)
    bad = client.post("/api/v1/alerts/bulk-action", headers=headers, json={
        "alert_ids": ids, "action": "explode"})
    assert bad.status_code == 422
    ok = client.post("/api/v1/alerts/bulk-action", headers=headers, json={
        "alert_ids": ids, "action": "freeze", "actor": "analyst-a"})
    assert ok.json()["succeeded"] == len(ids)
    again = client.post("/api/v1/alerts/bulk-action", headers=headers, json={
        "alert_ids": ids, "action": "release", "actor": "analyst-a"})
    assert again.json()["succeeded"] == 0
    assert again.json()["failed"] == len(ids)


def test_bulk_tenant_isolation():
    headers_a, headers_b = tenant(), tenant()
    ids = make_alerts(headers_a, 1)
    r = client.post("/api/v1/alerts/bulk-action", headers=headers_b, json={
        "alert_ids": ids, "action": "freeze"})
    assert r.json()["succeeded"] == 0 and r.json()["failed"] == 1


def test_saved_filter_crud_and_apply():
    headers = tenant()
    ids = make_alerts(headers, 2)
    created = client.post("/api/v1/filters", headers=headers, json={
        "name": "Open P1", "owner": "analyst-a",
        "criteria": {"status": "OPEN"}})
    assert created.status_code == 200, created.text
    fid = created.json()["id"]
    listed = client.get("/api/v1/filters?owner=analyst-a",
                        headers=headers).json()
    assert any(f["id"] == fid for f in listed)
    applied = client.get(f"/api/v1/filters/{fid}/apply",
                         headers=headers).json()
    assert applied["count"] >= 2
    assert all(a["status"] == "OPEN" for a in applied["alerts"])
    # upsert same name updates criteria, no duplicate
    client.post("/api/v1/filters", headers=headers, json={
        "name": "Open P1", "owner": "analyst-a",
        "criteria": {"status": "FROZEN"}})
    listed = client.get("/api/v1/filters?owner=analyst-a",
                        headers=headers).json()
    assert sum(1 for f in listed if f["name"] == "Open P1") == 1
    # other tenant cannot see/apply/delete it
    other = tenant()
    assert client.get(f"/api/v1/filters/{fid}/apply",
                      headers=other).status_code == 404
    assert client.delete(f"/api/v1/filters/{fid}",
                         headers=other).status_code == 404
    assert client.delete(f"/api/v1/filters/{fid}",
                         headers=headers).status_code == 200


def test_filter_validation_and_matching():
    headers = tenant()
    bad = client.post("/api/v1/filters", headers=headers, json={
        "name": "bad", "criteria": {"drop_table": "x"}})
    assert bad.status_code == 422
    assert clean_criteria({"status": "OPEN", "assignee": ""}) == {
        "status": "OPEN"}
    alert = {"status": "OPEN", "priority": "P1", "account_id": "ACC-9",
             "sla_due": "2020-01-01T00:00:00+00:00"}
    assert alert_matches(alert, {"account_contains": "acc-",
                                 "sla_breached_only": True},
                         "2026-01-01T00:00:00+00:00")
    assert not alert_matches(alert, {"priority": "P2"},
                             "2026-01-01T00:00:00+00:00")


def test_export_schedule_simulation():
    headers = tenant()
    make_alerts(headers, 2)
    created = client.post("/api/v1/exports/schedules", headers=headers, json={
        "name": "Daily open alerts", "format": "json", "cadence": "daily",
        "criteria": {"status": "OPEN"}})
    assert created.status_code == 200, created.text
    schedule = created.json()
    assert schedule["simulation"] is True and schedule["next_run_ts"]
    run = client.post(f"/api/v1/exports/schedules/{schedule['id']}/run",
                      headers=headers)
    assert run.status_code == 200, run.text
    body = run.json()
    assert body["simulation"] is True and body["delivered"] is False
    assert body["alert_count"] >= 2 and len(body["checksum_sha256"]) == 64
    listing = client.get("/api/v1/exports/schedules",
                         headers=headers).json()
    assert listing["simulation"] is True
    assert listing["runs"] and listing["runs"][0]["delivered"] is False
    assert listing["schedules"][0]["last_run_ts"]
    # validation + isolation
    assert client.post("/api/v1/exports/schedules", headers=headers, json={
        "name": "x", "format": "exe"}).status_code == 422
    assert client.post("/api/v1/exports/schedules", headers=headers, json={
        "name": "x", "cadence": "minutely"}).status_code == 422
    assert client.post(
        f"/api/v1/exports/schedules/{schedule['id']}/run",
        headers=tenant()).status_code == 404
    assert next_run("hourly") < next_run("weekly")


def test_queue_summary_and_alert_filters():
    headers = tenant()
    make_alerts(headers, 2)
    summary = client.get("/api/v1/analyst/queue-summary",
                         headers=headers).json()
    assert summary["open"] >= 2 and summary["unassigned_open"] >= 2
    filtered = client.get("/api/v1/alerts?status=OPEN&account_contains=ACC-V11",
                          headers=headers).json()
    assert filtered and all(a["account_id"] == "ACC-V11" for a in filtered)
    assert all("sla_breached" in a for a in filtered)


def test_i18n_labels_en_hi():
    en = client.get("/api/v1/i18n/labels?lang=en").json()
    hi = client.get("/api/v1/i18n/labels?lang=hi").json()
    assert en["labels"]["alert_queue"] == "Analyst alert queue"
    assert "synthetic" in hi["labels"]["subtitle"]
    assert hi["script"] == "latin"  # Roman Hindi, readable for the team
    assert client.get("/api/v1/i18n/labels?lang=fr").status_code == 422
    assert labels("hi")["available"] == ["en", "hi"]


def test_dashboard_accessibility_and_i18n_toggle():
    page = client.get("/").text
    assert "v2.0.0" in page and "Analyst Workflow" in page
    assert 'class="skip"' in page and "Skip to alert queue" in page
    assert 'aria-live="polite"' in page and ":focus-visible" in page
    assert "prefers-reduced-motion" in page
    assert "setLang('hi')" in page and "data-i18n" in page
    assert "bulkAction" in page and "alertcheck" in page
    assert "saveFilter" in page and "createSchedule" in page
    assert 'aria-label="Select alert' in page
