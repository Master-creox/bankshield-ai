"""BankShield AI — FastAPI core (v0.4, Phase 2 Upgrade).

Defensive prototype. Synthetic data only. No real bank system is
connected, scanned or touched.
"""
from __future__ import annotations

import asyncio
import os
import secrets as _secrets
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from .dashboard import DASHBOARD_HTML
from .engine import AccountProfile, RiskEngine, TxnEvent
from .generator import (SCENARIOS, corporate_profile, retail_profile,
                        run_all_scenarios, run_demo)
from .database import database_config, sqlite_path
from .notifications import TEMPLATES, render_notification
from .rbac import rbac_enabled, require_role, role_for_key
from .security import (TokenBucketLimiter, api_key_configured,
                       rate_limit_middleware, require_api_key)
from .threat_intel import ThreatIntel, parse_blocklist
from .events import EventBus, sse_format
from .incident import build_incident_report, incident_markdown
from .store import Store
from .velocity import make_velocity_counters
from .webhooks import WebhookNotifier

app = FastAPI(title="BankShield AI", version="0.4.0",
              description="Real-time bank fraud firewall prototype — synthetic data only.")
app.state.rate_limiter = TokenBucketLimiter(
    int(os.environ.get("BANKSHIELD_RATE_LIMIT_PER_MIN", "300")))
rate_limit_middleware(app, app.state.rate_limiter)

engine = RiskEngine()
_DB_PATH = sqlite_path()
store = Store(_DB_PATH)
bus = EventBus()
velocity = make_velocity_counters(_DB_PATH)
webhooks = WebhookNotifier()
threat_intel = ThreatIntel()
threat_intel.load(store.threat_intel_entries())
engine.weight_adjustments = store.signal_adjustments()
app.state.threat_intel = threat_intel
app.state.bus = bus
app.state.velocity = velocity
app.state.webhooks = webhooks


def _publish(event_type: str, payload: dict, webhook: bool = False) -> dict:
    event = bus.publish(event_type, payload)
    if webhook:
        result = webhooks.send(event_type, payload)
        store.record_webhook(event_type, result)
    return event

# Synthetic account registry (demo profiles; a real bank would load its own)
PROFILES: dict[str, AccountProfile] = {
    corporate_profile().account_id: corporate_profile(),
    retail_profile().account_id: retail_profile(),
}


def profile_for(account_id: str) -> AccountProfile:
    return PROFILES.setdefault(account_id, AccountProfile(account_id=account_id))


class LoginEvent(BaseModel):
    account_id: str
    device_id: str
    ip: str
    country: str = "IN"
    home_country: str = "IN"
    failed_attempts_10m: int = 0
    distinct_accounts_from_ip_10m: int = 0
    minutes_since_last_login: float | None = None
    last_login_country: str | None = None
    otp_requests_10m: int = 0
    api_requests_per_minute: int = 0
    headless_browser: bool = False
    lat: float | None = None
    lon: float | None = None
    last_lat: float | None = None
    last_lon: float | None = None


class TransactionEvent(BaseModel):
    transaction_id: str
    from_account: str
    to_account: str
    amount: float = Field(gt=0)
    channel: str = "net_banking"
    device_id: str | None = None
    ip: str | None = None
    beneficiary_added_minutes_ago: float | None = None
    maker_id: str | None = None
    checker_id: str | None = None
    maker_device: str | None = None
    checker_device: str | None = None
    maker_ip: str | None = None
    checker_ip: str | None = None
    approval_seconds: float | None = None
    session_risk: int = 0
    deepfake_approval_suspected: bool = False
    prompt_injection_attempt: bool = False
    api_requests_per_minute: int = 0
    headless_browser: bool = False


class BeneficiaryCheck(BaseModel):
    account_id: str
    payee_account: str
    amount: float = Field(gt=0)
    added_minutes_ago: float


class MakerCheckerCheck(BaseModel):
    maker_id: str
    checker_id: str
    maker_device: str | None = None
    checker_device: str | None = None
    maker_ip: str | None = None
    checker_ip: str | None = None
    approval_seconds: float | None = None


class AlertAction(BaseModel):
    action: str  # release | confirm_fraud | freeze | assign | escalate | note
    actor: str = "analyst"
    assignee: str | None = None
    note: str | None = None


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return DASHBOARD_HTML


@app.get("/api/v1/health")
def health() -> dict:
    return {"status": "ok", "service": "bankshield-ai", "version": "0.4.0",
            "phase": "2-upgrade",
            "data": "synthetic only", "prototype": True,
            "admin_auth_enabled": api_key_configured(),
            "rate_limit_per_min": app.state.rate_limiter.limit,
            "velocity_backend": velocity.backend,
            "webhook": webhooks.status(),
            "event_subscribers": bus.subscriber_count,
            "rbac_enabled": rbac_enabled(),
            "roles": ["viewer", "analyst", "admin"],
            "threat_intel": threat_intel.summary(),
            "database": {k: v for k, v in database_config().items()
                         if k != "url"},
            "feedback_adjusted_rules": len(engine.weight_adjustments)}


@app.post("/api/v1/events/login")
def score_login(event: LoginEvent) -> dict:
    result = engine.score_login(
        account_id=event.account_id, profile=profile_for(event.account_id),
        device_id=event.device_id, ip=event.ip, country=event.country,
        home_country=event.home_country,
        failed_attempts_10m=event.failed_attempts_10m,
        distinct_accounts_from_ip_10m=event.distinct_accounts_from_ip_10m,
        minutes_since_last_login=event.minutes_since_last_login,
        last_login_country=event.last_login_country,
        otp_requests_10m=event.otp_requests_10m,
        api_requests_per_minute=event.api_requests_per_minute,
        headless_browser=event.headless_browser,
        ip_blocklisted=threat_intel.check(event.ip)["blocklisted"],
        lat=event.lat, lon=event.lon,
        last_lat=event.last_lat, last_lon=event.last_lon)
    _publish("login_scored", {"account_id": event.account_id,
                              "score": result.get("score"),
                              "decision": result.get("decision")},
             webhook=result.get("decision") in ("HOLD", "BLOCK"))
    return {"account_id": event.account_id, **result}


@app.post("/api/v1/transactions/score")
def score_transaction(event: TransactionEvent) -> dict:
    txn = TxnEvent(ts=datetime.now(timezone.utc),
                   ip_blocklisted=threat_intel.check(event.ip)["blocklisted"],
                   **event.model_dump())
    result = engine.score_transaction(txn, profile_for(event.from_account))
    store.save_decision(event.transaction_id, event.from_account, event.amount,
                        result["score"], result["decision"], result["signals"])
    if result["decision"] == "ALLOW":
        profile_for(event.from_account).learn(
            event.amount, txn.ts.hour, event.device_id, event.to_account)
    counters = {
        "account_1h": velocity.incr(f"account:{event.from_account}", event.amount, 3600),
        "account_10m": velocity.incr(f"account:{event.from_account}", event.amount, 600),
        "payee_1h": velocity.incr(f"payee:{event.to_account}", event.amount, 3600),
    }
    if event.ip:
        counters["ip_10m"] = velocity.incr(f"ip:{event.ip}", 0, 600)
    _publish("transaction_scored",
             {"transaction_id": event.transaction_id,
              "account_id": event.from_account, "amount": event.amount,
              "score": result["score"], "decision": result["decision"],
              "signals": [sig["rule"] for sig in result["signals"]]},
             webhook=result["decision"] in ("HOLD", "BLOCK"))
    notification = render_notification(result["decision"], event.amount,
                                       event.transaction_id)
    return {"transaction_id": event.transaction_id, **result,
            "velocity": counters,
            "customer_notification_preview": notification}


@app.post("/api/v1/beneficiaries/check")
def check_beneficiary(check: BeneficiaryCheck) -> dict:
    cooling = check.added_minutes_ago < 60
    risk = 0
    reasons = []
    if cooling and check.amount >= 100_000:
        risk, reasons = 70, ["Large first transfer inside 60-minute cooling period — hold recommended"]
    elif cooling:
        risk, reasons = 35, ["New beneficiary inside cooling period — step-up recommended"]
    senders = engine.payee_senders.get(check.payee_account, set())
    if len(senders) >= 5:
        risk = min(100, risk + 25)
        reasons.append(f"Payee received from {len(senders)} unrelated senders (mule fan-in)")
    return {"payee_account": check.payee_account, "risk": risk,
            "cooling_active": cooling, "reasons": reasons}


@app.post("/api/v1/maker-checker/verify")
def verify_maker_checker(check: MakerCheckerCheck) -> dict:
    violations = []
    if check.maker_device and check.maker_device == check.checker_device:
        violations.append("maker_checker_same_device")
    if check.maker_ip and check.maker_ip == check.checker_ip and check.maker_id != check.checker_id:
        violations.append("maker_checker_same_ip")
    if check.approval_seconds is not None and check.approval_seconds < 30:
        violations.append("instant_checker_approval")
    return {"integrity_ok": not violations, "violations": violations,
            "action": "AUTO_HOLD" if violations else "ALLOW"}


@app.get("/api/v1/alerts", dependencies=[Depends(require_role("viewer"))])
def list_alerts(status: str | None = None) -> list:
    return store.alerts(status)


@app.get("/api/v1/alerts/{alert_id}", dependencies=[Depends(require_role("viewer"))])
def alert_detail(alert_id: int) -> dict:
    alert = store.alert_detail(alert_id)
    if alert is None:
        raise HTTPException(404, "alert not found")
    return alert


@app.post("/api/v1/alerts/{alert_id}/action",
          dependencies=[Depends(require_role("analyst"))])
def alert_action(alert_id: int, body: AlertAction) -> dict:
    if body.action not in ("release", "confirm_fraud", "freeze",
                           "assign", "escalate", "note"):
        raise HTTPException(422, "unknown alert action")
    try:
        updated = store.alert_action(alert_id, body.action, body.actor,
                                     assignee=body.assignee, note=body.note)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if updated is None:
        raise HTTPException(404, "alert not found")
    feedback = store.apply_feedback(alert_id, body.action, body.actor)
    if feedback:
        engine.weight_adjustments = store.signal_adjustments()
        updated["feedback_adjustments"] = feedback
    _publish("alert_action", {"alert_id": alert_id, "action": body.action,
                              "actor": body.actor, "status": updated["status"]},
             webhook=body.action in ("confirm_fraud", "freeze", "escalate"))
    return updated


@app.get("/api/v1/audit", dependencies=[Depends(require_role("analyst"))])
def audit_log(limit: int = 50) -> list:
    return store.audit(min(limit, 200))


@app.get("/api/v1/accounts/{account_id}/risk")
def account_risk(account_id: str) -> dict:
    profile = profile_for(account_id)
    recent = [d for d in store.recent_decisions(100) if d["account_id"] == account_id][:10]
    return {**profile.summary(), "recent_decisions": recent}


@app.get("/api/v1/graph/mule-suspects")
def mule_suspects() -> list:
    return engine.graph.suspects()


@app.get("/api/v1/graph/summary")
def graph_summary() -> dict:
    return engine.graph.summary()


@app.get("/api/v1/stats")
def stats() -> dict:
    return store.stats()


@app.get("/api/v1/stats/series")
def stats_series() -> dict:
    return store.series()


@app.get("/api/v1/decisions")
def decisions(limit: int = 20) -> list:
    return store.recent_decisions(min(limit, 100))


@app.post("/api/v1/demo/run", dependencies=[Depends(require_role("admin"))])
def demo_run() -> dict:
    """Run the 1,113-transaction synthetic attack replay on a fresh engine
    and record a sample of decisions for the dashboard."""
    fresh = RiskEngine()
    result = run_demo(fresh)
    # Seed dashboard with the first attack decisions (full set stays in stats
    # of the demo result; storing 1,113 rows is fine too, but keep it light)
    from .generator import attack_transactions, corporate_profile as cp
    sample_engine = RiskEngine()
    for txn in attack_transactions()[:30]:
        r = sample_engine.score_transaction(txn, cp())
        store.save_decision(txn.transaction_id, txn.from_account, txn.amount,
                            r["score"], r["decision"], r["signals"])
    _publish("demo_run", {"attempted": result.get("attempted_transactions"),
                          "detection_at": result.get("detection_at_transaction"),
                          "protected_percent": result.get("protected_percent")})
    return result


@app.get("/api/v1/events/history")
def events_history(limit: int = 50) -> list:
    return bus.history(min(limit, 200))


@app.get("/api/v1/events/stream")
async def events_stream(once: int = 0, api_key: str | None = None):
    """Server-Sent Events live feed. EventSource cannot send headers, so
    when admin auth is configured the dashboard passes ?api_key=.
    ?once=1 returns the buffered history snapshot and closes (tests)."""
    if rbac_enabled() and role_for_key(api_key) is None:
        raise HTTPException(401, "valid api_key query parameter required")
    async def gen():
        for event in bus.history(50):
            yield sse_format(event)
        if once:
            return
        queue = bus.subscribe()
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    yield sse_format(event)
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            bus.unsubscribe(queue)
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


@app.get("/api/v1/velocity/{account_id}")
def velocity_snapshot(account_id: str) -> dict:
    return {"account_id": account_id, "backend": velocity.backend,
            "account_10m": velocity.snapshot(f"account:{account_id}", 600),
            "account_1h": velocity.snapshot(f"account:{account_id}", 3600)}


@app.get("/api/v1/webhooks/status", dependencies=[Depends(require_role("viewer"))])
def webhook_status() -> dict:
    return {**webhooks.status(), "deliveries": store.webhook_deliveries(20)}


@app.post("/api/v1/webhooks/test", dependencies=[Depends(require_role("admin"))])
def webhook_test() -> dict:
    result = webhooks.send("webhook_test",
                           {"service": "bankshield-ai", "version": "0.4.0",
                            "data": "synthetic only"})
    store.record_webhook("webhook_test", result)
    _publish("webhook_test", result)
    return result


@app.get("/api/v1/incident/report.json",
         dependencies=[Depends(require_role("analyst"))])
def incident_json() -> dict:
    report = build_incident_report(store, engine)
    report["cases"] = store.cases()
    report["threat_intel"] = threat_intel.summary()
    report["feedback_weights"] = store.feedback_weights()
    return report


@app.get("/api/v1/incident/report.md",
         dependencies=[Depends(require_role("analyst"))])
def incident_md() -> PlainTextResponse:
    report = incident_json()
    return PlainTextResponse(
        incident_markdown(report), media_type="text/markdown",
        headers={"Content-Disposition":
                 "attachment; filename=bankshield-incident-report.md"})


@app.get("/api/v1/scenarios")
def list_scenarios() -> dict:
    return {"scenarios": sorted(SCENARIOS), "data": "synthetic only"}


@app.post("/api/v1/scenarios/run", dependencies=[Depends(require_role("admin"))])
def scenarios_run() -> dict:
    return run_all_scenarios()


@app.post("/api/v1/scenarios/{name}/run",
          dependencies=[Depends(require_role("admin"))])
def scenario_run(name: str) -> dict:
    fn = SCENARIOS.get(name)
    if fn is None:
        raise HTTPException(404, f"unknown scenario; choose from {sorted(SCENARIOS)}")
    return fn(RiskEngine())


# --- v0.4 Phase 2 Upgrade: cases, threat intel, notifications, feedback ---
class CaseCreate(BaseModel):
    title: str
    account_id: str | None = None
    priority: str = "P2"
    assignee: str | None = None
    summary: str | None = None
    alert_ids: list[int] = []
    actor: str = "analyst"


class CaseAction(BaseModel):
    action: str  # close | reopen | assign | escalate | note
    actor: str = "analyst"
    assignee: str | None = None
    summary: str | None = None


class ThreatIntelImport(BaseModel):
    content: str  # local file content pasted/uploaded by analyst
    source: str = "local-file"
    actor: str = "analyst"


class NotificationPreview(BaseModel):
    decision: str  # STEP_UP | HOLD | BLOCK
    amount: float = Field(gt=0)
    reference: str
    language: str = "hinglish"


@app.get("/api/v1/auth/whoami")
def whoami(x_api_key: str | None = Header(default=None)) -> dict:
    return {"role": role_for_key(x_api_key),
            "rbac_enabled": rbac_enabled(),
            "roles": ["viewer", "analyst", "admin"],
            "note": "send X-API-Key header; viewer=read, analyst=actions, "
                    "admin=demo/scenarios/webhook-test/feedback-reset"}


@app.get("/api/v1/cases", dependencies=[Depends(require_role("viewer"))])
def list_cases(status: str | None = None) -> list:
    return store.cases(status)


@app.post("/api/v1/cases", dependencies=[Depends(require_role("analyst"))])
def create_case(body: CaseCreate) -> dict:
    case = store.create_case(body.title, body.account_id, body.priority,
                             body.assignee, body.summary, body.alert_ids,
                             body.actor)
    _publish("case_created", {"case_id": case["id"], "title": body.title,
                              "alerts": case["alert_count"]})
    return case


@app.get("/api/v1/cases/{case_id}",
         dependencies=[Depends(require_role("viewer"))])
def case_detail(case_id: int) -> dict:
    case = store.case_detail(case_id)
    if case is None:
        raise HTTPException(404, "case not found")
    return case


@app.post("/api/v1/cases/{case_id}/alerts/{alert_id}",
          dependencies=[Depends(require_role("analyst"))])
def link_alert(case_id: int, alert_id: int) -> dict:
    try:
        case = store.link_alert_to_case(case_id, alert_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    if case is None:
        raise HTTPException(404, "case not found")
    _publish("case_alert_linked", {"case_id": case_id, "alert_id": alert_id})
    return case


@app.post("/api/v1/cases/{case_id}/action",
          dependencies=[Depends(require_role("analyst"))])
def case_action(case_id: int, body: CaseAction) -> dict:
    try:
        case = store.case_action(case_id, body.action, body.actor,
                                 assignee=body.assignee,
                                 summary=body.summary)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if case is None:
        raise HTTPException(404, "case not found")
    _publish("case_action", {"case_id": case_id, "action": body.action,
                             "status": case["status"]},
             webhook=body.action in ("escalate", "close"))
    return case


@app.get("/api/v1/threat-intel",
         dependencies=[Depends(require_role("viewer"))])
def threat_intel_list() -> dict:
    return {**threat_intel.summary(),
            "entries_detail": store.threat_intel_entries()}


@app.post("/api/v1/threat-intel/import",
          dependencies=[Depends(require_role("analyst"))])
def threat_intel_import(body: ThreatIntelImport) -> dict:
    entries, errors = parse_blocklist(body.content, body.source)
    added = store.import_threat_intel(entries, body.actor)
    threat_intel.load(store.threat_intel_entries())
    _publish("threat_intel_imported", {"added": added,
                                       "total": threat_intel.summary()["entries"]})
    return {"parsed": len(entries), "added": added, "errors": errors,
            "total_entries": threat_intel.summary()["entries"]}


@app.get("/api/v1/threat-intel/check/{ip}",
         dependencies=[Depends(require_role("viewer"))])
def threat_intel_check(ip: str) -> dict:
    return threat_intel.check(ip)


@app.get("/api/v1/notifications/templates")
def notification_templates() -> dict:
    return {"templates": TEMPLATES, "sent": False,
            "note": "preview only — prototype never sends SMS/email"}


@app.post("/api/v1/notifications/preview")
def notification_preview(body: NotificationPreview) -> dict:
    rendered = render_notification(body.decision, body.amount,
                                   body.reference, body.language)
    if rendered is None:
        raise HTTPException(422, "decision must be STEP_UP, HOLD or BLOCK")
    return rendered


@app.get("/api/v1/feedback/weights",
         dependencies=[Depends(require_role("viewer"))])
def feedback_weights() -> dict:
    return {"weights": store.feedback_weights(),
            "bounds": f"adjustment clamped to +/-{store.MAX_ADJUSTMENT}",
            "audit": "every change in feedback_log + audit_log"}


@app.post("/api/v1/feedback/reset",
          dependencies=[Depends(require_role("admin"))])
def feedback_reset() -> dict:
    removed = store.reset_feedback()
    engine.weight_adjustments = {}
    _publish("feedback_reset", {"rules_reset": removed})
    return {"rules_reset": removed}
