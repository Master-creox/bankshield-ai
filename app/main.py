"""BankShield AI — FastAPI core (v1.9.0, Frontend Upgrade).

Defensive prototype. Synthetic data only. No real bank system is
connected, scanned or touched.
"""
from __future__ import annotations

import asyncio
import os
import uuid
from datetime import timedelta
import secrets as _secrets
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import HTMLResponse, PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from .dashboard import DASHBOARD_HTML
from .engine import (RULE_CHANGELOG, RULE_VERSION, AccountProfile,
                     RiskEngine, TxnEvent)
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
from .channels import CHANNEL_PROFILES, channel_profile, cooling_enforcement, normalize_channel
from .pdf_report import markdown_to_pdf
from .tenancy import DEFAULT_TENANT, normalize_tenant, tenant_key
from .velocity import make_velocity_counters
from .webhooks import WebhookNotifier
from .crypto import FieldCipher, mask
from .mfa import (OTP_MAX_ATTEMPTS, OTP_TTL_SECONDS, MfaService,
                  mfa_demo_mode)
from .waf import waf_enabled, waf_middleware, waf_mode
from .config import validate_config
from fastapi.middleware.gzip import GZipMiddleware
from .hardening import (RELEASE_MANIFEST, TTLCache, body_size_middleware,
                        production_readiness, safe_request_id)
from .workflow import (CADENCES, EXPORT_FORMATS, alert_matches,
                       clean_criteria, labels as i18n_labels, next_run,
                       simulate_export)
from .final_suite import (EXECUTIVE_HTML, compliance_mapping,
                          executive_summary, run_attack_simulation_suite)
from .phase5 import ModelRegistry, StreamBroker, fraud_rings, risk_journey
from .phase5_upgrade import (BackpressureStream, ab_test_simulation,
                             correlate_alerts, fraud_ring_visualization)
from .phase5_level2 import (ExactlyOnceStream, apply_ring_case_links,
                            explain_features, ring_case_link_plan,
                            run_sla_escalations, sla_escalation_plan)
from .phase5_level3 import (SchemaRegistry, fairness_audit,
                            fraud_ring_evolution,
                            shift_handover_report)
from .phase5_level4 import (WindowStream, fraud_ring_forecast,
                            incident_timeline, model_monitoring,
                            window_aggregate)
from .phase5_level5 import (control_center as phase5_control_center,
                            executive_phase5_report,
                            final_phase5_simulation)
from .adaptive import (PLAYBOOKS, AdaptiveThresholds, AttackerProfiler,
                       FederatedSimulation, PlaybookEngine,
                       assess_voice_approval, guard_chatbot_input)

app = FastAPI(title="BankShield AI", version="1.9.0",
              description="Real-time bank fraud firewall prototype — synthetic data only.")
app.state.rate_limiter = TokenBucketLimiter(
    int(os.environ.get("BANKSHIELD_RATE_LIMIT_PER_MIN", "300")))
rate_limit_middleware(app, app.state.rate_limiter)
body_size_middleware(app)
app.add_middleware(GZipMiddleware, minimum_size=1024)

import time as _time
@app.middleware("http")
async def request_tracing(request: Request, call_next):
    request_id = safe_request_id(request.headers.get("X-Request-Id"))
    request.state.request_id = request_id
    start = _time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{(_time.perf_counter()-start)*1000:.2f}"
    return response

def _error(request: Request, status: int, message, details=None):
    rid = getattr(request.state, "request_id", None) or request.headers.get("X-Request-Id") or uuid.uuid4().hex
    body = {"detail": message,
            "error": {"code": status, "message": str(message),
                      "request_id": rid, "details": details}}
    return JSONResponse(body, status_code=status, headers={"X-Request-Id": rid})

@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return _error(request, exc.status_code, exc.detail)

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return _error(request, 422, "validation error", exc.errors())

@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    return _error(request, 500, "internal error")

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
        result = webhooks.send_with_retry(event_type, payload)
        store.record_webhook(event_type, result)
        if result.get("dead_letter"):
            store.record_dead_letter(event_type, result)
    return event


# Phase 4 adaptive defence state (shared across tenant engines)
adaptive_thresholds = AdaptiveThresholds()
engine.adaptive = adaptive_thresholds
attacker_profiler = AttackerProfiler()
federated = FederatedSimulation()
playbook_engine = PlaybookEngine()
app.state.adaptive_thresholds = adaptive_thresholds
app.state.attacker_profiler = attacker_profiler
app.state.federated = federated
app.state.playbooks = playbook_engine

stream_broker = StreamBroker()
model_registry = ModelRegistry()
backpressure_stream = BackpressureStream(capacity=100, policy="reject")
exactly_once_stream = ExactlyOnceStream()
schema_registry = SchemaRegistry()
window_stream = WindowStream()
app.state.stream_broker = stream_broker
app.state.model_registry = model_registry
app.state.backpressure_stream = backpressure_stream
app.state.exactly_once_stream = exactly_once_stream
app.state.schema_registry = schema_registry
app.state.window_stream = window_stream

cipher = FieldCipher()
mfa = MfaService()
app.state.cipher = cipher
app.state.mfa = mfa


def _on_waf_block(event: dict) -> None:
    store.record_waf_event(event)
    _publish("waf_block", event, webhook=event.get("action") == "blocked")


waf_middleware(app, on_block=_on_waf_block)

# Synthetic account registry, scoped per tenant (v0.5 isolation):
# same account_id in two banks = two separate profiles/engines/graphs.
PROFILES: dict[tuple[str, str], AccountProfile] = {}
ENGINES: dict[str, RiskEngine] = {DEFAULT_TENANT: engine}


def engine_for(tenant_id: str = DEFAULT_TENANT) -> RiskEngine:
    tenant = normalize_tenant(tenant_id)
    if tenant not in ENGINES:
        fresh = RiskEngine()
        fresh.weight_adjustments = store.signal_adjustments()
        fresh.adaptive = adaptive_thresholds
        ENGINES[tenant] = fresh
    return ENGINES[tenant]


def profile_for(account_id: str, tenant_id: str = DEFAULT_TENANT) -> AccountProfile:
    tenant = normalize_tenant(tenant_id)
    key = (tenant, account_id)
    if key not in PROFILES:
        if tenant == DEFAULT_TENANT and account_id == corporate_profile().account_id:
            profile = corporate_profile()
        elif tenant == DEFAULT_TENANT and account_id == retail_profile().account_id:
            profile = retail_profile()
        else:
            profile = AccountProfile(account_id=account_id)
        profile.tenant_id = tenant
        PROFILES[key] = profile
    return PROFILES[key]


def tenant_of(header_value: str | None, body_value: str | None = None) -> str:
    try:
        return normalize_tenant(body_value or header_value)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


class LoginEvent(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "tenant_id": "demo-bank", "account_id": "ACC-1001",
        "device_id": "dev-1", "ip": "203.0.113.10", "country": "IN",
        "sim_changed_hours_ago": 6, "failed_attempts_10m": 7}]}}
    tenant_id: str | None = None
    account_id: str
    device_id: str
    ip: str
    country: str = "IN"
    home_country: str = "IN"
    failed_attempts_10m: int = Field(default=0, ge=0, le=100000)
    distinct_accounts_from_ip_10m: int = 0
    minutes_since_last_login: float | None = None
    last_login_country: str | None = None
    otp_requests_10m: int = Field(default=0, ge=0, le=100000)
    api_requests_per_minute: int = Field(default=0, ge=0, le=1000000)
    headless_browser: bool = False
    lat: float | None = None
    lon: float | None = None
    last_lat: float | None = None
    last_lon: float | None = None
    sim_changed_hours_ago: float | None = None
    device_changed_hours_ago: float | None = None
    sim_swap_suspected: bool = False


class TransactionEvent(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "tenant_id": "demo-bank", "transaction_id": "TXN-9001",
        "from_account": "ACC-1001", "to_account": "ACC-2002",
        "amount": 75000, "channel": "upi",
        "beneficiary_added_minutes_ago": 20,
        "sim_changed_hours_ago": 5}]}}
    tenant_id: str | None = None
    transaction_id: str
    from_account: str
    to_account: str
    amount: float = Field(gt=0, le=1_000_000_000)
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
    session_risk: int = Field(default=0, ge=0, le=100)
    deepfake_approval_suspected: bool = False
    prompt_injection_attempt: bool = False
    api_requests_per_minute: int = Field(default=0, ge=0, le=1000000)
    headless_browser: bool = False
    sim_changed_hours_ago: float | None = None
    device_changed_hours_ago: float | None = None
    sim_swap_suspected: bool = False
    sensitive_reference: str | None = None  # stored encrypted only (v0.6)
    # Deepfake / voice-approval detector inputs (v0.9 simulation)
    approval_channel: str = "app"  # app | voice | video
    voice_clone_probability: float | None = Field(default=None, ge=0, le=1)
    voice_liveness_score: float | None = Field(default=None, ge=0, le=1)
    video_liveness_score: float | None = Field(default=None, ge=0, le=1)
    lip_sync_mismatch: bool = False


class BeneficiaryCheck(BaseModel):
    tenant_id: str | None = None
    account_id: str
    payee_account: str
    amount: float = Field(gt=0, le=1_000_000_000)
    added_minutes_ago: float
    channel: str = "net_banking"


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


@app.get("/api/v1/frontend/config")
def frontend_config() -> dict:
    """v1.9.0 frontend manifest for the purple-blue-gold SOC UI."""
    return {"version": "1.9.0", "phase": "frontend-upgrade",
            "release": "Frontend Upgrade",
            "theme": {"name": "purple-blue-golden",
                      "purple": "#7c3aed", "blue": "#2563eb",
                      "gold": "#f2c14e", "gradients": True},
            "layout": {"responsive": True,
                       "breakpoints_px": [640, 900],
                       "sticky_topbar": True, "table_scroll": True},
            "panels": ["health_score", "live_charts", "decision_mix",
                       "fraud_ring_graph", "model_monitoring",
                       "alert_queue", "recent_decisions"],
            "languages": ["en", "hi"], "hindi_script": "roman",
            "accessibility": ["skip_link", "focus_visible",
                              "aria_live", "canvas_fallback_bars",
                              "reduced_motion", "keyboard_buttons"],
            "external_assets": False, "data": "synthetic only",
            "prototype": True,
            "note": "defensive prototype frontend; no real bank "
                    "system is connected"}


_security_cache = TTLCache(ttl_seconds=5.0)

def security_status() -> dict:
    cached, hit = _security_cache.get(_security_status_uncached)
    return {**cached, "cache_hit": hit, "cache_ttl_seconds": 5.0}

def _security_status_uncached() -> dict:
    return {"waf_enabled": waf_enabled(), "waf_mode": waf_mode(),
            "waf_events": store.waf_summary(),
            "security_headers": ["CSP", "X-Content-Type-Options",
                                 "X-Frame-Options", "Referrer-Policy",
                                 "Permissions-Policy", "HSTS on HTTPS"],
            "field_encryption": cipher.status(),
            "mfa": mfa.status(),
            "audit_chain": store.verify_audit_chain(),
            "rbac_enabled": rbac_enabled(),
            "rate_limit_per_min": app.state.rate_limiter.limit}


@app.get("/api/v1/health")
def health() -> dict:
    return {"status": "ok", "service": "bankshield-ai", "version": "1.9.0",
            "phase": "frontend-upgrade",
            "api_stability": "v1 frozen; additive changes only",
            "config": validate_config(),
            "multi_tenant": True, "default_tenant": DEFAULT_TENANT,
            "channels": sorted(CHANNEL_PROFILES),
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
            "feedback_adjusted_rules": len(engine.weight_adjustments),
            "security": security_status(),
            "adaptive": {"attackers": attacker_profiler.summary(),
                         "thresholds_adapted": sum(
                             1 for t in adaptive_thresholds.all_thresholds()
                             if t["adapted"]),
                         "federated_round": federated.status()["round"],
                         "playbooks": playbook_engine.summary()}}


@app.get("/api/v1/ready")
def ready() -> dict:
    config = validate_config()
    checks = {"config_valid": config["valid"],
              "database": bool(database_config()),
              "audit_chain": store.verify_audit_chain().get("valid", True)}
    return {"ready": all(checks.values()), "checks": checks,
            "version": "1.9.0", "phase": "frontend-upgrade", "data": "synthetic only"}


@app.get("/api/v1/config/validate")
def config_validate() -> dict:
    return validate_config()


@app.get("/api/v1/security/review",
         dependencies=[Depends(require_role("admin"))])
def security_review() -> dict:
    """v1.0 stable-release production-readiness review (honest)."""
    return production_readiness()


@app.get("/api/v1/release/info")
def release_info() -> dict:
    """Stable release manifest: version, API freeze, docs, SBOM."""
    return RELEASE_MANIFEST


@app.get("/api/v1/rules")
def rules_info() -> dict:
    """Phase 1 Final rule versioning — which rules scored a decision."""
    return {"rule_version": RULE_VERSION, "changelog": RULE_CHANGELOG,
            "decision_bands": {"ALLOW": "0-39", "STEP_UP": "40-64",
                               "HOLD": "65-84", "BLOCK": "85-100"},
            "guardrails": ["trusted_pattern_cap", "weak_signals_only_cap"],
            "data": "synthetic only"}


@app.post("/api/v1/events/login")
def score_login(event: LoginEvent,
                x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, event.tenant_id)
    result = engine_for(tenant).score_login(
        account_id=event.account_id, profile=profile_for(event.account_id, tenant),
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
        last_lat=event.last_lat, last_lon=event.last_lon,
        sim_changed_hours_ago=event.sim_changed_hours_ago,
        device_changed_hours_ago=event.device_changed_hours_ago,
        sim_swap_suspected=event.sim_swap_suspected)
    actor = attacker_profiler.observe(
        tenant_id=tenant, ip=event.ip, device_id=event.device_id,
        account_id=event.account_id, signals=result.get("signals"),
        decision=result.get("decision"), score=result.get("score", 0))
    _publish("login_scored", {"tenant_id": tenant, "account_id": event.account_id,
                              "score": result.get("score"),
                              "decision": result.get("decision")},
             webhook=result.get("decision") in ("HOLD", "BLOCK"))
    return {"tenant_id": tenant, "account_id": event.account_id, **result,
            "attacker_profile": actor,
            "recommended_playbooks": playbook_engine.recommend(
                result.get("signals", []), result.get("decision", "ALLOW"))}


@app.post("/api/v1/transactions/score")
def score_transaction(event: TransactionEvent,
                      x_tenant_id: str | None = Header(default=None),
                      x_session_token: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, event.tenant_id)
    session_info = None
    if x_session_token:  # session protection: validate when presented
        try:
            payload = mfa.verify_session(x_session_token)
        except ValueError as exc:
            raise HTTPException(401, str(exc))
        if store.session_revoked(payload["jti"]):
            raise HTTPException(401, "session revoked")
        if payload["sub"] != event.from_account or payload["tenant_id"] != tenant:
            raise HTTPException(403, "session does not match account/tenant")
        session_info = {"verified": True, "device_id": payload["device_id"]}
    data = event.model_dump()
    data.pop("sensitive_reference", None)  # encrypted separately, not scored
    data["tenant_id"] = tenant
    data["channel"] = normalize_channel(event.channel)
    txn = TxnEvent(ts=datetime.now(timezone.utc),
                   ip_blocklisted=threat_intel.check(event.ip)["blocklisted"],
                   **data)
    result = engine_for(tenant).score_transaction(
        txn, profile_for(event.from_account, tenant))
    encrypted_ref = (cipher.encrypt(event.sensitive_reference)
                      if event.sensitive_reference else None)
    store.save_decision(event.transaction_id, event.from_account, event.amount,
                        result["score"], result["decision"], result["signals"],
                        tenant_id=tenant, encrypted_reference=encrypted_ref)
    if result["decision"] == "ALLOW":
        profile_for(event.from_account, tenant).learn(
            event.amount, txn.ts.hour, event.device_id, event.to_account)
    counters = {
        "account_1h": velocity.incr(tenant_key(tenant, "account", event.from_account), event.amount, 3600),
        "account_10m": velocity.incr(tenant_key(tenant, "account", event.from_account), event.amount, 600),
        "payee_1h": velocity.incr(tenant_key(tenant, "payee", event.to_account), event.amount, 3600),
    }
    if event.ip:
        counters["ip_10m"] = velocity.incr(tenant_key(tenant, "ip", event.ip), 0, 600)
    _publish("transaction_scored",
             {"tenant_id": tenant, "transaction_id": event.transaction_id,
              "account_id": event.from_account, "amount": event.amount,
              "score": result["score"], "decision": result["decision"],
              "signals": [sig["rule"] for sig in result["signals"]]},
             webhook=result["decision"] in ("HOLD", "BLOCK"))
    actor = attacker_profiler.observe(
        tenant_id=tenant, ip=event.ip, device_id=event.device_id,
        account_id=event.from_account, signals=result["signals"],
        decision=result["decision"], score=result["score"],
        channel=data["channel"])
    recommended = playbook_engine.recommend(result["signals"],
                                            result["decision"])
    notification = render_notification(result["decision"], event.amount,
                                       event.transaction_id)
    return {"tenant_id": tenant, "transaction_id": event.transaction_id, **result,
            "velocity": counters, "session": session_info,
            "sensitive_reference": (
                {"stored": "encrypted", "masked": mask(event.sensitive_reference)}
                if event.sensitive_reference else None),
            "customer_notification_preview": notification,
            "attacker_profile": actor,
            "recommended_playbooks": recommended}


@app.post("/api/v1/beneficiaries/check")
def check_beneficiary(check: BeneficiaryCheck,
                      x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, check.tenant_id)
    enforcement = cooling_enforcement(check.channel, check.amount,
                                      check.added_minutes_ago)
    risk, reasons = 0, []
    if enforcement["enforced"]:
        risk, reasons = 80, [enforcement["reason"] + " — HOLD enforced"]
    elif enforcement["cooling_active"]:
        risk, reasons = 35, ["New beneficiary inside cooling period — step-up recommended"]
    senders = engine_for(tenant).payee_senders.get(check.payee_account, set())
    if len(senders) >= 5:
        risk = min(100, risk + 25)
        reasons.append(f"Payee received from {len(senders)} unrelated senders (mule fan-in)")
    return {"tenant_id": tenant, "payee_account": check.payee_account,
            "risk": risk, "cooling_active": enforcement["cooling_active"],
            "cooling_enforced": enforcement["enforced"],
            "cooling": enforcement, "reasons": reasons}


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
def list_alerts(status: str | None = None, priority: str | None = None,
                severity: str | None = None, assignee: str | None = None,
                account_contains: str | None = None, limit: int = 100,
                x_tenant_id: str | None = Header(default=None)) -> list:
    return store.alerts(status, tenant_of(x_tenant_id) if x_tenant_id else None,
                        priority=priority, severity=severity,
                        assignee=assignee,
                        account_contains=account_contains, limit=limit)


@app.get("/api/v1/alerts/correlation",
         dependencies=[Depends(require_role("viewer"))])
def alerts_correlation(window_minutes: int = 60,
                       x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **correlate_alerts(
        store.alerts(tenant_id=tenant, limit=500), window_minutes)}


@app.get("/api/v1/alerts/{alert_id}", dependencies=[Depends(require_role("viewer"))])
def alert_detail(alert_id: int,
                 x_tenant_id: str | None = Header(default=None)) -> dict:
    alert = store.alert_detail(
        alert_id, tenant_of(x_tenant_id) if x_tenant_id else None)
    if alert is None:
        raise HTTPException(404, "alert not found")
    return alert


@app.post("/api/v1/alerts/{alert_id}/action",
          dependencies=[Depends(require_role("analyst"))])
def alert_action(alert_id: int, body: AlertAction,
                 x_tenant_id: str | None = Header(default=None)) -> dict:
    if body.action not in ("release", "confirm_fraud", "freeze",
                           "assign", "escalate", "note"):
        raise HTTPException(422, "unknown alert action")
    try:
        updated = store.alert_action(
            alert_id, body.action, body.actor, assignee=body.assignee,
            note=body.note,
            tenant_id=tenant_of(x_tenant_id) if x_tenant_id else None)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if updated is None:
        raise HTTPException(404, "alert not found")
    feedback = store.apply_feedback(alert_id, body.action, body.actor)
    if body.action in ("confirm_fraud", "release"):
        adaptive_thresholds.feedback(
            tenant_id=updated.get("tenant_id") or DEFAULT_TENANT,
            channel="net_banking", outcome=body.action, actor=body.actor)
    if feedback:
        for tenant_engine in ENGINES.values():
            tenant_engine.weight_adjustments = store.signal_adjustments()
        updated["feedback_adjustments"] = feedback
    _publish("alert_action", {"alert_id": alert_id, "action": body.action,
                              "actor": body.actor, "status": updated["status"]},
             webhook=body.action in ("confirm_fraud", "freeze", "escalate"))
    return updated


@app.get("/api/v1/audit", dependencies=[Depends(require_role("analyst"))])
def audit_log(limit: int = 50) -> list:
    return store.audit(min(limit, 200))


@app.get("/api/v1/accounts/{account_id}/risk")
def account_risk(account_id: str,
                 x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    profile = profile_for(account_id, tenant)
    recent = [d for d in store.recent_decisions(100, tenant)
              if d["account_id"] == account_id][:10]
    return {**profile.summary(), **profile.customer_risk(),
            "recent_decisions": recent}


@app.get("/api/v1/customers/{account_id}/risk-profile")
def customer_risk_profile(account_id: str,
                          x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    profile = profile_for(account_id, tenant)
    decisions = [d for d in store.recent_decisions(200, tenant)
                 if d["account_id"] == account_id]
    held = sum(1 for d in decisions if d["decision"] in ("HOLD", "BLOCK"))
    return {"tenant_id": tenant, **profile.summary(),
            **profile.customer_risk(),
            "scored_transactions": len(decisions),
            "held_or_blocked": held,
            "recommendation": ("enhanced monitoring + call-back for high value"
                               if profile.customer_risk()["customer_risk_band"] == "HIGH"
                               else "standard monitoring")}


@app.get("/api/v1/graph/mule-suspects")
def mule_suspects(x_tenant_id: str | None = Header(default=None)) -> list:
    return engine_for(tenant_of(x_tenant_id)).graph.suspects()


@app.get("/api/v1/graph/summary")
def graph_summary(x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **engine_for(tenant).graph.summary()}


@app.get("/api/v1/graph/export")
def graph_export(x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **engine_for(tenant).graph.export()}


@app.get("/api/v1/stats")
def stats(x_tenant_id: str | None = Header(default=None)) -> dict:
    return store.stats(tenant_of(x_tenant_id) if x_tenant_id else None)


@app.get("/api/v1/stats/series")
def stats_series(x_tenant_id: str | None = Header(default=None)) -> dict:
    return store.series(tenant_of(x_tenant_id) if x_tenant_id else None)


@app.get("/api/v1/decisions")
def decisions(limit: int = 20,
              x_tenant_id: str | None = Header(default=None)) -> list:
    return store.recent_decisions(
        min(limit, 100), tenant_of(x_tenant_id) if x_tenant_id else None)


@app.get("/api/v1/tenants")
def list_tenants() -> dict:
    return {"default_tenant": DEFAULT_TENANT,
            "active_engines": sorted(ENGINES),
            "tenants_with_decisions": store.tenants(),
            "isolation": "decisions/alerts/cases/profiles/velocity/graph "
                         "are tenant-scoped (X-Tenant-Id header)"}


@app.get("/api/v1/channels")
def list_channels() -> dict:
    return {"channels": [channel_profile(name) for name in CHANNEL_PROFILES],
            "note": "prototype scoring defaults, not any bank's real limits"}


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
async def events_stream(request: Request, once: int = 0,
                        api_key: str | None = None,
                        last_event_id: int | None = None):
    """Server-Sent Events live feed. EventSource cannot send headers, so
    when admin auth is configured the dashboard passes ?api_key=.
    ?once=1 returns the buffered history snapshot and closes (tests)."""
    if rbac_enabled() and role_for_key(api_key) is None:
        raise HTTPException(401, "valid api_key query parameter required")
    # Phase 2 Final reconnect/resume: EventSource sends Last-Event-ID
    # automatically; ?last_event_id= works for other clients/tests.
    resume_from = last_event_id
    if resume_from is None:
        hdr = request.headers.get("last-event-id")
        resume_from = int(hdr) if hdr and hdr.isdigit() else None
    async def gen():
        last_sent = 0
        if resume_from is not None:
            replay = bus.since(resume_from)
            if replay["gap"]:
                yield sse_format({"id": replay["latest_id"],
                                  "type": "replay_gap",
                                  "data": {"missed_before_id":
                                           replay["oldest_id"],
                                           "action": "refetch history/stats"}})
            for event in replay["events"]:
                last_sent = event["id"]; yield sse_format(event)
        else:
            for event in bus.history(50):
                last_sent = event["id"]; yield sse_format(event)
        if once:
            return
        queue = bus.subscribe()
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    if event["id"] <= last_sent:
                        continue  # dedupe replay/live overlap
                    last_sent = event["id"]
                    yield sse_format(event)
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            bus.unsubscribe(queue)
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


@app.get("/api/v1/velocity/{account_id}")
def velocity_snapshot(account_id: str,
                      x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    key = tenant_key(tenant, "account", account_id)
    return {"tenant_id": tenant, "account_id": account_id,
            "backend": velocity.backend,
            "account_10m": velocity.snapshot(key, 600),
            "account_1h": velocity.snapshot(key, 3600)}


@app.get("/api/v1/webhooks/status", dependencies=[Depends(require_role("viewer"))])
def webhook_status() -> dict:
    return {**webhooks.status(), "deliveries": store.webhook_deliveries(20),
            "dead_letters": store.webhook_dead_letters(20)}


@app.post("/api/v1/webhooks/test", dependencies=[Depends(require_role("admin"))])
def webhook_test() -> dict:
    result = webhooks.send_with_retry("webhook_test",
                           {"service": "bankshield-ai", "version": "1.9.0",
                            "data": "synthetic only"})
    store.record_webhook("webhook_test", result)
    if result.get("dead_letter"):
        store.record_dead_letter("webhook_test", result)
    _publish("webhook_test", result)
    return result


@app.get("/api/v1/incident/report.json",
         dependencies=[Depends(require_role("analyst"))])
def incident_json() -> dict:
    report = build_incident_report(store, engine)
    report["cases"] = store.cases()
    report["threat_intel"] = threat_intel.summary()
    report["feedback_weights"] = store.feedback_weights()
    report["security"] = security_status()
    report["rule_version"] = RULE_VERSION
    report["rule_changelog"] = RULE_CHANGELOG
    report["event_bus"] = {"latest_id": bus.latest_id,
                           "subscribers": bus.subscriber_count}
    return report


@app.get("/api/v1/incident/report.md",
         dependencies=[Depends(require_role("analyst"))])
def incident_md() -> PlainTextResponse:
    report = incident_json()
    return PlainTextResponse(
        incident_markdown(report), media_type="text/markdown",
        headers={"Content-Disposition":
                 "attachment; filename=bankshield-incident-report.md"})


@app.get("/api/v1/incident/report.pdf",
         dependencies=[Depends(require_role("analyst"))])
def incident_pdf() -> Response:
    report = incident_json()
    pdf = markdown_to_pdf(incident_markdown(report))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition":
                             "attachment; filename=bankshield-incident-report.pdf"})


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
    tenant_id: str | None = None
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
    amount: float = Field(gt=0, le=1_000_000_000)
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
def list_cases(status: str | None = None,
               x_tenant_id: str | None = Header(default=None)) -> list:
    return store.cases(status, tenant_of(x_tenant_id) if x_tenant_id else None)


@app.post("/api/v1/cases", dependencies=[Depends(require_role("analyst"))])
def create_case(body: CaseCreate,
                x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    case = store.create_case(body.title, body.account_id, body.priority,
                             body.assignee, body.summary, body.alert_ids,
                             body.actor, tenant_id=tenant)
    _publish("case_created", {"case_id": case["id"], "title": body.title,
                              "alerts": case["alert_count"]})
    return case


@app.get("/api/v1/cases/{case_id}",
         dependencies=[Depends(require_role("viewer"))])
def case_detail(case_id: int,
                x_tenant_id: str | None = Header(default=None)) -> dict:
    case = store.case_detail(
        case_id, tenant_of(x_tenant_id) if x_tenant_id else None)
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
    for tenant_engine in ENGINES.values():
        tenant_engine.weight_adjustments = {}
    _publish("feedback_reset", {"rules_reset": removed})
    return {"rules_reset": removed}


# --- v0.6 Phase 3 Upgrade: enterprise security layers ---
class VaultStore(BaseModel):
    tenant_id: str | None = None
    label: str
    value: str  # synthetic sensitive value; stored encrypted only
    actor: str = "analyst"


class MfaChallenge(BaseModel):
    tenant_id: str | None = None
    account_id: str
    device_id: str


class MfaVerify(BaseModel):
    challenge_id: str
    otp: str


class SessionVerify(BaseModel):
    token: str


class BackupImport(BaseModel):
    backup: dict
    actor: str = "admin"


@app.get("/api/v1/security/status", dependencies=[Depends(require_role("viewer"))])
def security_status_endpoint() -> dict:
    return security_status()


@app.get("/api/v1/security/waf/events",
         dependencies=[Depends(require_role("analyst"))])
def waf_events(limit: int = 50) -> dict:
    return {"summary": store.waf_summary(),
            "events": store.waf_events(min(limit, 200))}


@app.get("/api/v1/security/audit-chain/verify",
         dependencies=[Depends(require_role("analyst"))])
def audit_chain_verify() -> dict:
    return store.verify_audit_chain()


@app.post("/api/v1/security/vault", dependencies=[Depends(require_role("analyst"))])
def vault_store(body: VaultStore,
                x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    stored = store.vault_store(tenant, body.label, cipher.encrypt(body.value),
                               mask(body.value), body.actor)
    _publish("vault_store", {"id": stored["id"], "label": body.label})
    return {**stored, "stored": "encrypted", "encryption": cipher.status()}


@app.get("/api/v1/security/vault", dependencies=[Depends(require_role("viewer"))])
def vault_list(x_tenant_id: str | None = Header(default=None)) -> list:
    return store.vault_list(tenant_of(x_tenant_id) if x_tenant_id else None)


@app.get("/api/v1/security/vault/{vault_id}/reveal",
         dependencies=[Depends(require_role("admin"))])
def vault_reveal(vault_id: int) -> dict:
    row = store.vault_ciphertext(vault_id)
    if row is None:
        raise HTTPException(404, "vault entry not found")
    try:
        value = cipher.decrypt(row["ciphertext"])
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    store.audit_entry("admin", "vault_reveal", f"vault:{vault_id}",
                      "synthetic value revealed to admin role")
    return {"id": vault_id, "label": row["label"], "value": value,
            "note": "synthetic demo value; reveal is audited"}


@app.post("/api/v1/mfa/challenge")
def mfa_challenge(body: MfaChallenge,
                  x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    otp, salt, otp_hash = mfa.new_otp()
    challenge_id = uuid.uuid4().hex
    expires = datetime.now(timezone.utc) + timedelta(seconds=OTP_TTL_SECONDS)
    store.mfa_create(challenge_id, tenant, body.account_id, body.device_id,
                     salt, otp_hash, expires.isoformat())
    _publish("mfa_challenge", {"account_id": body.account_id,
                               "device_id": body.device_id})
    out = {"challenge_id": challenge_id, "account_id": body.account_id,
           "device_id": body.device_id, "tenant_id": tenant,
           "expires_in_seconds": OTP_TTL_SECONDS,
           "delivery": "simulated — no SMS/email sent",
           "device_already_bound": any(
               b["device_id"] == body.device_id and b["status"] == "BOUND"
               for b in store.device_bindings(tenant, body.account_id))}
    if mfa_demo_mode():
        out["demo_otp"] = otp
        out["demo_warning"] = ("BANKSHIELD_MFA_DEMO_MODE=true — OTP shown "
                               "for simulation only, never in production")
    return out


@app.post("/api/v1/mfa/verify")
def mfa_verify(body: MfaVerify) -> dict:
    challenge = store.mfa_get(body.challenge_id)
    if challenge is None:
        raise HTTPException(404, "challenge not found")
    if challenge["status"] != "PENDING":
        raise HTTPException(409, f"challenge already {challenge['status']}")
    if challenge["expires_ts"] < datetime.now(timezone.utc).isoformat():
        store.mfa_update(body.challenge_id, "EXPIRED")
        raise HTTPException(410, "OTP expired — request a new challenge")
    attempts = challenge["attempts"] + 1
    if not mfa.check_otp(body.otp, challenge["otp_salt"],
                         challenge["otp_hash"]):
        status = "LOCKED" if attempts >= OTP_MAX_ATTEMPTS else "PENDING"
        store.mfa_update(body.challenge_id, status, attempts)
        store.audit_entry(challenge["account_id"], "mfa_verify_failed",
                          f"account:{challenge['account_id']}",
                          f"attempt {attempts}/{OTP_MAX_ATTEMPTS}")
        raise HTTPException(401, f"invalid OTP (attempt {attempts}/"
                                 f"{OTP_MAX_ATTEMPTS})")
    store.mfa_update(body.challenge_id, "VERIFIED", attempts)
    store.bind_device(challenge["tenant_id"], challenge["account_id"],
                      challenge["device_id"])
    session = mfa.issue_session(challenge["account_id"],
                                challenge["device_id"],
                                challenge["tenant_id"])
    _publish("mfa_verified", {"account_id": challenge["account_id"],
                              "device_id": challenge["device_id"]})
    return {"verified": True, "account_id": challenge["account_id"],
            "device_id": challenge["device_id"], "device_bound": True,
            "session": session}


@app.get("/api/v1/mfa/devices", dependencies=[Depends(require_role("viewer"))])
def mfa_devices(account_id: str | None = None,
                x_tenant_id: str | None = Header(default=None)) -> list:
    return store.device_bindings(
        tenant_of(x_tenant_id) if x_tenant_id else None, account_id)


@app.post("/api/v1/mfa/devices/revoke",
          dependencies=[Depends(require_role("admin"))])
def mfa_device_revoke(body: MfaChallenge,
                      x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    revoked = store.revoke_device(tenant, body.account_id, body.device_id)
    if not revoked:
        raise HTTPException(404, "device binding not found")
    return {"revoked": True, "account_id": body.account_id,
            "device_id": body.device_id, "tenant_id": tenant}


@app.post("/api/v1/sessions/verify")
def session_verify(body: SessionVerify) -> dict:
    try:
        payload = mfa.verify_session(body.token)
    except ValueError as exc:
        raise HTTPException(401, str(exc))
    if store.session_revoked(payload["jti"]):
        raise HTTPException(401, "session revoked")
    return {"valid": True, "account_id": payload["sub"],
            "device_id": payload["device_id"],
            "tenant_id": payload["tenant_id"], "exp": payload["exp"]}


@app.post("/api/v1/sessions/revoke",
          dependencies=[Depends(require_role("admin"))])
def session_revoke(body: SessionVerify) -> dict:
    try:
        payload = mfa.verify_session(body.token)
    except ValueError as exc:
        raise HTTPException(401, str(exc))
    store.revoke_session(payload["jti"])
    return {"revoked": True, "account_id": payload["sub"]}


@app.get("/api/v1/security/backup/export",
         dependencies=[Depends(require_role("admin"))])
def backup_export() -> dict:
    backup = store.export_backup()
    store.audit_entry("admin", "backup_exported", "backup",
                      f"checksum {backup['checksum_sha256'][:12]}…")
    return backup


@app.post("/api/v1/security/backup/import",
          dependencies=[Depends(require_role("admin"))])
def backup_import(body: BackupImport) -> dict:
    try:
        result = store.import_backup(body.backup, body.actor)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    threat_intel.load(store.threat_intel_entries())
    for tenant_engine in ENGINES.values():
        tenant_engine.weight_adjustments = store.signal_adjustments()
    _publish("backup_imported", {"total_rows": result["total_rows"]})
    return result


# --- v0.9 Phase 4: adaptive AI defence ---
class ThresholdFeedback(BaseModel):
    tenant_id: str | None = None
    channel: str = "net_banking"
    outcome: str  # confirm_fraud | release
    actor: str = "analyst"


class VoiceApprovalCheck(BaseModel):
    approval_channel: str = "voice"  # voice | video | app
    voice_clone_probability: float | None = Field(default=None, ge=0, le=1)
    voice_liveness_score: float | None = Field(default=None, ge=0, le=1)
    video_liveness_score: float | None = Field(default=None, ge=0, le=1)
    lip_sync_mismatch: bool = False
    amount: float = 0


class ChatbotGuardCheck(BaseModel):
    tenant_id: str | None = None
    text: str
    session_risk: int = Field(default=0, ge=0, le=100)
    account_id: str | None = None
    ip: str | None = None
    device_id: str | None = None


class FederatedUpdate(BaseModel):
    tenant_id: str
    weight_deltas: dict[str, float]
    sample_count: int
    epsilon: float = 1.0


class PlaybookRunCreate(BaseModel):
    tenant_id: str | None = None
    playbook: str
    account_id: str | None = None
    signals: list[dict] = []
    requested_by: str = "system"


class PlaybookDecision(BaseModel):
    actor: str = "analyst"


@app.get("/api/v1/adaptive/status", dependencies=[Depends(require_role("viewer"))])
def adaptive_status() -> dict:
    return {"phase": "frontend-upgrade", "version": "1.9.0",
            "attackers": attacker_profiler.summary(),
            "thresholds": adaptive_thresholds.all_thresholds(),
            "federated": federated.status(),
            "playbooks": playbook_engine.summary(),
            "data": "synthetic only",
            "honest_scope": "detector inputs simulated; no real voice/video "
                            "model, no real bank data"}


@app.get("/api/v1/adaptive/attackers", dependencies=[Depends(require_role("viewer"))])
def adaptive_attackers(x_tenant_id: str | None = Header(default=None)) -> list:
    return attacker_profiler.profiles(
        tenant_of(x_tenant_id) if x_tenant_id else None)


@app.get("/api/v1/adaptive/thresholds")
def adaptive_thresholds_list(channel: str = "net_banking",
                             x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"current": adaptive_thresholds.thresholds(
                tenant, normalize_channel(channel)),
            "all": adaptive_thresholds.all_thresholds()}


@app.post("/api/v1/adaptive/thresholds/feedback",
          dependencies=[Depends(require_role("analyst"))])
def adaptive_threshold_feedback(body: ThresholdFeedback,
                                x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    try:
        result = adaptive_thresholds.feedback(
            tenant_id=tenant, channel=normalize_channel(body.channel),
            outcome=body.outcome, actor=body.actor)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    store.audit_entry(body.actor, "adaptive_threshold_feedback",
                      f"tenant:{tenant}", f"{body.channel} {body.outcome}")
    _publish("adaptive_threshold_feedback",
             {"tenant_id": tenant, "channel": body.channel,
              "outcome": body.outcome, "moved": result["moved"]})
    return result


@app.post("/api/v1/adaptive/deepfake/assess")
def deepfake_assess(body: VoiceApprovalCheck) -> dict:
    return assess_voice_approval(**body.model_dump())


@app.post("/api/v1/chatbot/guard")
def chatbot_guard(body: ChatbotGuardCheck,
                  x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    result = guard_chatbot_input(body.text, session_risk=body.session_risk)
    actor = None
    if not result["chatbot_action_allowed"]:
        actor = attacker_profiler.observe(
            tenant_id=tenant, ip=body.ip, device_id=body.device_id,
            account_id=body.account_id,
            signals=[{"rule": "prompt_injection_guard_block"}],
            decision="BLOCK", score=result["risk_score"], channel="chatbot")
        _publish("chatbot_guard_block",
                 {"tenant_id": tenant, "risk_score": result["risk_score"],
                  "categories": [c["category"] for c in result["categories"]]},
                 webhook=True)
    return {"tenant_id": tenant, **result, "attacker_profile": actor,
            "recommended_playbooks": playbook_engine.recommend(
                [{"rule": "prompt_injection_guard_block"}])
            if not result["chatbot_action_allowed"] else []}


@app.get("/api/v1/federated/status", dependencies=[Depends(require_role("viewer"))])
def federated_status() -> dict:
    return federated.status()


@app.post("/api/v1/federated/updates",
          dependencies=[Depends(require_role("analyst"))])
def federated_submit(body: FederatedUpdate) -> dict:
    tenant = tenant_of(None, body.tenant_id)
    try:
        return federated.submit(tenant_id=tenant,
                                weight_deltas=body.weight_deltas,
                                sample_count=body.sample_count,
                                epsilon=body.epsilon)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@app.post("/api/v1/federated/aggregate",
          dependencies=[Depends(require_role("admin"))])
def federated_aggregate() -> dict:
    result = federated.aggregate()
    _publish("federated_aggregate",
             {"aggregated": result.get("aggregated"),
              "round": result.get("round")})
    return result


@app.post("/api/v1/federated/simulate",
          dependencies=[Depends(require_role("admin"))])
def federated_simulate(tenants: int = 4) -> dict:
    result = federated.simulate(tenants)
    _publish("federated_simulate", {"round": result.get("round"),
                                    "tenants": result.get("tenants")})
    return result


@app.get("/api/v1/graph/risk-propagation")
def graph_risk_propagation(
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant,
            **engine_for(tenant).graph.risk_propagation()}


@app.get("/api/v1/playbooks", dependencies=[Depends(require_role("viewer"))])
def list_playbooks() -> dict:
    return {"playbooks": [{"name": name, **book}
                          for name, book in PLAYBOOKS.items()],
            "approval_required": True,
            "note": "recommendation automatic, execution needs analyst "
                    "approval; actions simulated"}


@app.get("/api/v1/playbooks/runs", dependencies=[Depends(require_role("viewer"))])
def list_playbook_runs(x_tenant_id: str | None = Header(default=None)) -> list:
    return playbook_engine.runs(
        tenant_of(x_tenant_id) if x_tenant_id else None)


@app.post("/api/v1/playbooks/runs",
          dependencies=[Depends(require_role("analyst"))])
def create_playbook_run(body: PlaybookRunCreate,
                        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id, body.tenant_id)
    try:
        run = playbook_engine.create_run(
            playbook=body.playbook, tenant_id=tenant,
            account_id=body.account_id, signals=body.signals,
            requested_by=body.requested_by)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    store.audit_entry(body.requested_by, "playbook_run_created",
                      f"playbook:{run['run_id']}", body.playbook)
    _publish("playbook_run_created",
             {"run_id": run["run_id"], "playbook": body.playbook,
              "tenant_id": tenant})
    return run


@app.post("/api/v1/playbooks/runs/{run_id}/approve",
          dependencies=[Depends(require_role("analyst"))])
def approve_playbook_run(run_id: str, body: PlaybookDecision) -> dict:
    try:
        run = playbook_engine.decide(run_id, approve=True, actor=body.actor)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if run is None:
        raise HTTPException(404, "playbook run not found")
    store.audit_entry(body.actor, "playbook_run_approved",
                      f"playbook:{run_id}", run["playbook"])
    _publish("playbook_run_approved", {"run_id": run_id,
                                       "playbook": run["playbook"]},
             webhook=True)
    return run


@app.post("/api/v1/playbooks/runs/{run_id}/reject",
          dependencies=[Depends(require_role("analyst"))])
def reject_playbook_run(run_id: str, body: PlaybookDecision) -> dict:
    try:
        run = playbook_engine.decide(run_id, approve=False, actor=body.actor)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if run is None:
        raise HTTPException(404, "playbook run not found")
    store.audit_entry(body.actor, "playbook_run_rejected",
                      f"playbook:{run_id}", run["playbook"])
    _publish("playbook_run_rejected", {"run_id": run_id,
                                       "playbook": run["playbook"]})
    return run


# --- v1.1.0 analyst workflow: bulk actions, saved filters,
#     export scheduling simulation, i18n labels ---
class BulkAlertAction(BaseModel):
    alert_ids: list[int] = Field(min_length=1, max_length=100)
    action: str
    actor: str = "analyst"
    assignee: str | None = None
    note: str | None = None


class SavedFilterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    owner: str = "analyst"
    criteria: dict = {}


class ExportScheduleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    owner: str = "analyst"
    format: str = "json"
    cadence: str = "daily"
    criteria: dict = {}


@app.get("/api/v1/i18n/labels")
def i18n(lang: str = "en") -> dict:
    try:
        return i18n_labels(lang)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@app.get("/api/v1/analyst/queue-summary",
         dependencies=[Depends(require_role("viewer"))])
def queue_summary(x_tenant_id: str | None = Header(default=None)) -> dict:
    return store.queue_summary(tenant_of(x_tenant_id))


@app.post("/api/v1/alerts/bulk-action",
          dependencies=[Depends(require_role("analyst"))])
def bulk_alert_action(body: BulkAlertAction,
                      x_tenant_id: str | None = Header(default=None)) -> dict:
    """Apply one action to many alerts; per-alert results, never a
    silent partial failure. Tenant-scoped, each action audited."""
    if body.action not in ("release", "confirm_fraud", "freeze",
                           "assign", "escalate", "note"):
        raise HTTPException(422, "unknown alert action")
    tenant = tenant_of(x_tenant_id)
    results, succeeded = [], 0
    for alert_id in dict.fromkeys(body.alert_ids):  # dedupe, keep order
        try:
            updated = store.alert_action(
                alert_id, body.action, body.actor,
                assignee=body.assignee, note=body.note, tenant_id=tenant)
        except ValueError as exc:
            results.append({"alert_id": alert_id, "ok": False,
                            "error": str(exc)})
            continue
        if updated is None:
            results.append({"alert_id": alert_id, "ok": False,
                            "error": "alert not found for tenant"})
            continue
        succeeded += 1
        results.append({"alert_id": alert_id, "ok": True,
                        "status": updated["status"]})
        if body.action in ("confirm_fraud", "release"):
            store.apply_feedback(alert_id, body.action, body.actor)
    store.audit_entry(body.actor, "bulk_alert_action",
                      f"alerts:{len(results)}",
                      f"{body.action} ok={succeeded}")
    _publish("bulk_alert_action",
             {"action": body.action, "actor": body.actor,
              "succeeded": succeeded, "total": len(results)},
             webhook=body.action in ("confirm_fraud", "freeze"))
    return {"action": body.action, "tenant_id": tenant,
            "succeeded": succeeded, "failed": len(results) - succeeded,
            "results": results, "data": "synthetic only"}


@app.get("/api/v1/filters", dependencies=[Depends(require_role("viewer"))])
def list_filters(owner: str | None = None,
                 x_tenant_id: str | None = Header(default=None)) -> list:
    return store.saved_filters(tenant_of(x_tenant_id), owner)


@app.post("/api/v1/filters", dependencies=[Depends(require_role("analyst"))])
def create_filter(body: SavedFilterCreate,
                  x_tenant_id: str | None = Header(default=None)) -> dict:
    try:
        criteria = clean_criteria(body.criteria)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return store.save_filter(tenant_of(x_tenant_id), body.owner,
                             body.name.strip(), criteria)


@app.get("/api/v1/filters/{filter_id}/apply",
         dependencies=[Depends(require_role("viewer"))])
def apply_filter(filter_id: int,
                 x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    saved = store.saved_filter(filter_id, tenant)
    if saved is None:
        raise HTTPException(404, "filter not found for tenant")
    now = datetime.now(timezone.utc).isoformat()
    matched = [a for a in store.alerts(tenant_id=tenant, limit=500)
               if alert_matches(a, saved["criteria"], now)]
    return {"filter": saved, "count": len(matched), "alerts": matched}


@app.delete("/api/v1/filters/{filter_id}",
            dependencies=[Depends(require_role("analyst"))])
def delete_filter(filter_id: int, actor: str = "analyst",
                  x_tenant_id: str | None = Header(default=None)) -> dict:
    if not store.delete_filter(filter_id, tenant_of(x_tenant_id), actor):
        raise HTTPException(404, "filter not found for tenant")
    return {"deleted": filter_id}


@app.get("/api/v1/exports/schedules",
         dependencies=[Depends(require_role("viewer"))])
def list_export_schedules(
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"schedules": store.export_schedules(tenant),
            "runs": store.export_runs(tenant),
            "simulation": True,
            "note": "scheduled exports are simulated — nothing is "
                    "emailed or uploaded; synthetic data only"}


@app.post("/api/v1/exports/schedules",
          dependencies=[Depends(require_role("analyst"))])
def create_export_schedule(
        body: ExportScheduleCreate,
        x_tenant_id: str | None = Header(default=None)) -> dict:
    if body.format not in EXPORT_FORMATS:
        raise HTTPException(422, f"format must be one of {EXPORT_FORMATS}")
    if body.cadence not in CADENCES:
        raise HTTPException(422, f"cadence must be one of {sorted(CADENCES)}")
    try:
        criteria = clean_criteria(body.criteria)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return store.create_export_schedule(
        tenant_of(x_tenant_id), body.owner, body.name.strip(), body.format,
        body.cadence, criteria, next_run(body.cadence))


@app.post("/api/v1/exports/schedules/{schedule_id}/run",
          dependencies=[Depends(require_role("analyst"))])
def run_export_schedule(schedule_id: int, actor: str = "analyst",
                        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    schedule = store.export_schedule(schedule_id, tenant)
    if schedule is None:
        raise HTTPException(404, "schedule not found for tenant")
    now = datetime.now(timezone.utc).isoformat()
    matched = [a for a in store.alerts(tenant_id=tenant, limit=500)
               if alert_matches(a, schedule["criteria"], now)]
    result = simulate_export(schedule, matched,
                             store.recent_decisions(100, tenant))
    return store.record_export_run(schedule, result,
                                   next_run(schedule["cadence"]), actor)


# --- Phase 4 Final suite (carried into v1.9.0): simulation suite, executive summary,
# honest compliance mapping (mapping only, never certification) ---
@app.get("/api/v1/simulation/suite",
         dependencies=[Depends(require_role("viewer"))])
def simulation_suite() -> dict:
    """End-to-end defensive attack simulation across all phases.

    Synthetic, in-process only — no real system is touched.
    """
    result = run_attack_simulation_suite()
    _publish("simulation_suite", {"passed": result["passed"],
                                  "total": result["total"],
                                  "all_passed": result["all_passed"]})
    store.audit_entry("system", "simulation_suite_run", "phase-4-final",
                      f"passed {result['passed']}/{result['total']} synthetic")
    return result


@app.get("/api/v1/executive/summary",
         dependencies=[Depends(require_role("viewer"))])
def executive_summary_endpoint(
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return executive_summary(store.stats(tenant), store.queue_summary(tenant),
                             store.verify_audit_chain())


@app.get("/api/v1/compliance/mapping",
         dependencies=[Depends(require_role("viewer"))])
def compliance_mapping_endpoint() -> dict:
    return compliance_mapping()


@app.get("/executive", response_class=HTMLResponse)
def executive_page() -> str:
    return EXECUTIVE_HTML


# --- Phase 5 (v1.3.0, carried into v1.9.0): streaming simulation, fraud rings,
# customer risk journey, ML model registry simulation ---
class StreamPublish(BaseModel):
    topic: str = Field(default="transactions", min_length=1, max_length=80)
    key: str = Field(default="ACC-1001", max_length=120)
    payload: dict = {}

class ModelRegister(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    version: str = Field(min_length=1, max_length=40)
    metrics: dict = {}
    stage: str = "staging"

@app.get("/api/v1/stream/status", dependencies=[Depends(require_role("viewer"))])
def stream_status() -> dict:
    return stream_broker.status()

@app.post("/api/v1/stream/publish", dependencies=[Depends(require_role("analyst"))])
def stream_publish(body: StreamPublish) -> dict:
    return stream_broker.publish(body.topic, body.key, body.payload)

@app.get("/api/v1/stream/poll", dependencies=[Depends(require_role("viewer"))])
def stream_poll(topic: str = "transactions", group: str = "soc",
                max_records: int = 50) -> dict:
    return stream_broker.poll(topic, group, max(1, min(max_records, 500)))

@app.post("/api/v1/stream/commit", dependencies=[Depends(require_role("analyst"))])
def stream_commit(topic: str = "transactions", group: str = "soc") -> dict:
    return stream_broker.commit(topic, group)

@app.post("/api/v1/stream/simulate", dependencies=[Depends(require_role("analyst"))])
def stream_simulate(count: int = 30) -> dict:
    result = stream_broker.simulate(count)
    _publish("stream_simulation", {"published": result["published"],
                                  "blocked": result["blocked"]})
    store.audit_entry("system", "stream_simulation", "phase-5",
                      f"published {result['published']} synthetic")
    return result

@app.get("/api/v1/graph/fraud-rings", dependencies=[Depends(require_role("viewer"))])
def graph_fraud_rings(min_size: int = 3,
                      x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant,
            **fraud_rings(engine_for(tenant).graph, max(2, min(min_size, 50)))}

@app.get("/api/v1/customers/{account_id}/risk-journey",
         dependencies=[Depends(require_role("viewer"))])
def customer_risk_journey(account_id: str,
                          x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **risk_journey(
        account_id, store.recent_decisions(500, tenant),
        store.alerts(tenant_id=tenant, limit=500))}

@app.get("/api/v1/models/registry", dependencies=[Depends(require_role("viewer"))])
def models_registry() -> dict:
    return model_registry.list()

@app.post("/api/v1/models/registry", dependencies=[Depends(require_role("admin"))])
def register_model(body: ModelRegister) -> dict:
    try:
        return model_registry.register(body.name, body.version,
                                       body.metrics, body.stage)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.get("/api/v1/models/{name}/compare", dependencies=[Depends(require_role("viewer"))])
def compare_model(name: str) -> dict:
    result = model_registry.compare(name)
    if not result["versions"]:
        raise HTTPException(404, "model not found")
    return result

@app.post("/api/v1/models/{name}/{version}/promote",
          dependencies=[Depends(require_role("admin"))])
def promote_model(name: str, version: str, actor: str = "admin") -> dict:
    result = model_registry.promote(name, version)
    if result is None:
        raise HTTPException(404, "model version not found")
    store.audit_entry(actor, "model_promoted", f"model:{name}", version)
    _publish("model_promoted", {"name": name, "version": version})
    return result

@app.get("/api/v1/models/{name}/drift", dependencies=[Depends(require_role("viewer"))])
def model_drift(name: str, current_f1: float = 0.90) -> dict:
    if not 0 <= current_f1 <= 1:
        raise HTTPException(422, "current_f1 must be 0..1")
    result = model_registry.drift(name, current_f1)
    if result is None:
        raise HTTPException(404, "champion model not found")
    return result


# --- v1.4.0 Phase 5 Upgrade 1 (carried into v1.9.0): backpressure + dead-letter,
# fraud-ring visualization data, model A/B test, alert correlation ---
class BackpressurePublish(BaseModel):
    key: str = Field(default="ACC-1001", max_length=120)
    payload: dict = {}

class ABTestRequest(BaseModel):
    sample_size: int = Field(default=400, ge=10, le=10000)
    challenger_traffic: float = Field(default=0.2, gt=0, lt=1)
    seed: int = 42

@app.get("/api/v1/stream/backpressure/status",
         dependencies=[Depends(require_role("viewer"))])
def backpressure_status() -> dict:
    return backpressure_stream.status()

@app.post("/api/v1/stream/backpressure/publish",
          dependencies=[Depends(require_role("analyst"))])
def backpressure_publish(body: BackpressurePublish) -> dict:
    return backpressure_stream.publish(body.key, body.payload)

@app.post("/api/v1/stream/backpressure/process",
          dependencies=[Depends(require_role("analyst"))])
def backpressure_process(max_records: int = 50) -> dict:
    return backpressure_stream.process(max(1, min(max_records, 1000)))

@app.post("/api/v1/stream/backpressure/simulate",
          dependencies=[Depends(require_role("analyst"))])
def backpressure_simulate(count: int = 120, consumer_rate: int = 40,
                          poison_every: int = 17) -> dict:
    result = backpressure_stream.simulate(count, consumer_rate,
                                          poison_every)
    _publish("backpressure_simulation",
             {"published": result["published"],
              "rejected": result["rejected_backpressure"],
              "dead_lettered": result["dead_lettered_total"]})
    store.audit_entry("system", "backpressure_simulation",
                      "phase-5-upgrade-level-2",
                      f"published {result['published']} synthetic, "
                      f"rejected {result['rejected_backpressure']}, "
                      f"dlq {result['dead_lettered_total']}")
    return result

@app.get("/api/v1/stream/dead-letter",
         dependencies=[Depends(require_role("viewer"))])
def stream_dead_letter(limit: int = 50) -> dict:
    return backpressure_stream.dead_letters(max(1, min(limit, 500)))

@app.post("/api/v1/stream/dead-letter/replay",
          dependencies=[Depends(require_role("analyst"))])
def stream_dead_letter_replay(fix_poison: bool = True,
                              actor: str = "analyst") -> dict:
    result = backpressure_stream.replay_dead_letters(fix_poison)
    store.audit_entry(actor, "dead_letter_replay", "phase-5-upgrade-level-2",
                      f"replayed {result['replayed']} synthetic")
    _publish("dead_letter_replay", {"replayed": result["replayed"]})
    return result

@app.get("/api/v1/graph/fraud-rings/visualization",
         dependencies=[Depends(require_role("viewer"))])
def graph_fraud_ring_visualization(
        min_size: int = 3,
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **fraud_ring_visualization(
        engine_for(tenant).graph, max(2, min(min_size, 50)))}

@app.post("/api/v1/models/{name}/ab-test",
          dependencies=[Depends(require_role("analyst"))])
def model_ab_test(name: str, body: ABTestRequest) -> dict:
    try:
        result = ab_test_simulation(model_registry, name,
                                    body.sample_size,
                                    body.challenger_traffic, body.seed)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if result is None:
        raise HTTPException(
            404, "champion/challenger pair not found for model")
    store.audit_entry("system", "model_ab_test", f"model:{name}",
                      f"sample {result['sample_size']} synthetic, "
                      f"winner {result['winner']}")
    _publish("model_ab_test", {"model": name,
                               "winner": result["winner"]})
    return result



# --- v1.5.0 Phase 5 Upgrade Level 2 (carried into v1.9.0): exactly-once stream simulation,
# fraud-ring case linking, SHAP-like explainability, SLA escalation ---
class ExactlyOncePublish(BaseModel):
    producer_id: str = Field(default="bankshield-producer",
                             min_length=1, max_length=80)
    sequence: int = Field(default=0, ge=0)
    key: str = Field(default="ACC-1001", max_length=120)
    payload: dict = {}

class ExplainRequest(BaseModel):
    features: dict = {}

@app.get("/api/v1/stream/exactly-once/status",
         dependencies=[Depends(require_role("viewer"))])
def exactly_once_status() -> dict:
    return exactly_once_stream.status()

@app.post("/api/v1/stream/exactly-once/publish",
          dependencies=[Depends(require_role("analyst"))])
def exactly_once_publish(body: ExactlyOncePublish) -> dict:
    return exactly_once_stream.publish(body.producer_id, body.sequence,
                                       body.key, body.payload)

@app.post("/api/v1/stream/exactly-once/process",
          dependencies=[Depends(require_role("analyst"))])
def exactly_once_process(max_records: int = 100,
                         redeliver: bool = False) -> dict:
    return exactly_once_stream.process(max(1, min(max_records, 1000)),
                                       redeliver=redeliver)

@app.post("/api/v1/stream/exactly-once/simulate",
          dependencies=[Depends(require_role("analyst"))])
def exactly_once_simulate(count: int = 40,
                          duplicate_every: int = 4) -> dict:
    result = exactly_once_stream.simulate(count, duplicate_every)
    _publish("exactly_once_simulation",
             {"published_unique": result["published_unique"],
              "exactly_once_holds": result["exactly_once_holds"]})
    store.audit_entry("system", "exactly_once_simulation",
                      "phase-5-upgrade-level-2",
                      f"unique {result['published_unique']} synthetic, "
                      f"holds {result['exactly_once_holds']}")
    return result

@app.get("/api/v1/graph/fraud-rings/case-links",
         dependencies=[Depends(require_role("viewer"))])
def graph_fraud_ring_case_links(
        min_size: int = 3,
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **ring_case_link_plan(
        engine_for(tenant).graph,
        store.alerts(tenant_id=tenant, limit=500),
        store.cases(tenant_id=tenant),
        max(2, min(min_size, 50)))}

@app.post("/api/v1/graph/fraud-rings/case-links",
          dependencies=[Depends(require_role("analyst"))])
def graph_fraud_ring_case_links_apply(
        min_size: int = 3, actor: str = "analyst",
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    result = apply_ring_case_links(store, engine_for(tenant).graph,
                                   tenant, actor=actor,
                                   min_size=max(2, min(min_size, 50)))
    store.audit_entry(actor, "fraud_ring_case_linking",
                      "phase-5-upgrade-level-2",
                      f"created {result['created_count']} cases, "
                      f"skipped {result['skipped_count']}")
    _publish("fraud_ring_case_linking",
             {"created": result["created_count"]})
    return result

@app.post("/api/v1/models/{name}/explain",
          dependencies=[Depends(require_role("viewer"))])
def model_explain(name: str, body: ExplainRequest) -> dict:
    if name not in model_registry.models:
        raise HTTPException(404, "model not found")
    try:
        return explain_features(body.features, model_name=name)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.get("/api/v1/analyst/sla-escalations",
         dependencies=[Depends(require_role("viewer"))])
def analyst_sla_escalations(
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **sla_escalation_plan(
        store.alerts(tenant_id=tenant, limit=500))}

@app.post("/api/v1/analyst/sla-escalations/run",
          dependencies=[Depends(require_role("analyst"))])
def analyst_sla_escalations_run(
        actor: str = "system",
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    result = run_sla_escalations(store, tenant, actor=actor)
    store.audit_entry(actor, "sla_escalation_run",
                      "phase-5-upgrade-level-2",
                      f"applied {result['applied_count']} escalations")
    _publish("sla_escalation_run",
             {"applied": result["applied_count"]})
    return result


# --- v1.6.0 Phase 5 Upgrade Level 3 (carried into v1.9.0): schema registry simulation,
# fraud-ring temporal evolution, fairness audit, shift handover ---
class SchemaRegister(BaseModel):
    subject: str = Field(min_length=1, max_length=120)
    fields: dict
    compatibility: str = "BACKWARD"

class SchemaCheck(BaseModel):
    subject: str = Field(min_length=1, max_length=120)
    fields: dict
    compatibility: str | None = None

class SchemaValidate(BaseModel):
    subject: str = Field(min_length=1, max_length=120)
    payload: dict
    version: int | None = None

class FairnessAuditRequest(BaseModel):
    sample_size: int = Field(default=4000, ge=100, le=100000)
    seed: int = 42
    groups: list[dict] | None = None

@app.get("/api/v1/stream/schema-registry",
         dependencies=[Depends(require_role("viewer"))])
def schema_registry_list() -> dict:
    return schema_registry.list_subjects()

@app.get("/api/v1/stream/schema-registry/{subject}",
         dependencies=[Depends(require_role("viewer"))])
def schema_registry_get(subject: str,
                        version: int | None = None) -> dict:
    record = schema_registry.get(subject, version)
    if record is None:
        raise HTTPException(404, "schema subject/version not found")
    return record

@app.post("/api/v1/stream/schema-registry/check",
          dependencies=[Depends(require_role("viewer"))])
def schema_registry_check(body: SchemaCheck) -> dict:
    try:
        return schema_registry.check(body.subject, body.fields,
                                     body.compatibility)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.post("/api/v1/stream/schema-registry",
          dependencies=[Depends(require_role("analyst"))])
def schema_registry_register(body: SchemaRegister,
                             actor: str = "analyst") -> dict:
    try:
        result = schema_registry.register(body.subject, body.fields,
                                          body.compatibility)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if not result["registered"]:
        raise HTTPException(409, result["reason"])
    store.audit_entry(actor, "schema_registered",
                      "phase-5-upgrade-level-3",
                      f"{body.subject} v{result['version']}")
    _publish("schema_registered",
             {"subject": body.subject, "version": result["version"]})
    return result

@app.post("/api/v1/stream/schema-registry/validate",
          dependencies=[Depends(require_role("viewer"))])
def schema_registry_validate(body: SchemaValidate) -> dict:
    try:
        return schema_registry.validate_payload(
            body.subject, body.payload, body.version)
    except ValueError as exc:
        raise HTTPException(404, str(exc))

@app.get("/api/v1/graph/fraud-rings/evolution",
         dependencies=[Depends(require_role("viewer"))])
def graph_fraud_ring_evolution(
        windows: int = 4, min_size: int = 3,
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    return {"tenant_id": tenant, **fraud_ring_evolution(
        engine_for(tenant).graph, windows=windows, min_size=min_size)}

@app.post("/api/v1/models/{name}/fairness-audit",
          dependencies=[Depends(require_role("analyst"))])
def model_fairness_audit(name: str,
                         body: FairnessAuditRequest) -> dict:
    if name not in model_registry.models:
        raise HTTPException(404, "model not found")
    try:
        result = fairness_audit(name, sample_size=body.sample_size,
                                seed=body.seed, groups=body.groups)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    store.audit_entry("system", "model_fairness_audit",
                      f"model:{name}",
                      f"verdict {result['verdict']}, four-fifths "
                      f"{result['four_fifths_ratio']} (synthetic)")
    _publish("model_fairness_audit",
             {"model": name, "verdict": result["verdict"]})
    return result

@app.get("/api/v1/analyst/shift-handover",
         dependencies=[Depends(require_role("viewer"))])
def analyst_shift_handover(
        shift: str = "night", outgoing: str = "outgoing-analyst",
        incoming: str = "incoming-analyst", format: str = "json",
        x_tenant_id: str | None = Header(default=None)):
    tenant = tenant_of(x_tenant_id)
    report = shift_handover_report(store, tenant, shift=shift,
                                   outgoing=outgoing,
                                   incoming=incoming)
    if format == "markdown":
        return PlainTextResponse(report["markdown"],
                                 media_type="text/markdown")
    if format != "json":
        raise HTTPException(422, "format must be json or markdown")
    return {"tenant_id": tenant, **report}

# --- v1.7.0 Phase 5 Upgrade Level 4 (carried into v1.9.0): stream windowing/aggregation,
# fraud-ring risk forecasting, model monitoring, incident timeline ---
class WindowAggregateRequest(BaseModel):
    events: list[dict]
    window_type: str = "tumbling"
    window_seconds: float = Field(default=300, gt=0, le=86400)
    hop_seconds: float | None = Field(default=None, gt=0, le=86400)
    gap_seconds: float = Field(default=120, gt=0, le=86400)
    allowed_lateness_seconds: float = Field(default=60, ge=0, le=86400)
    watermark: float | None = None

class WindowIngestRequest(BaseModel):
    events: list[dict]

@app.get("/api/v1/stream/windows/status",
         dependencies=[Depends(require_role("viewer"))])
def stream_windows_status() -> dict:
    return window_stream.status()

@app.post("/api/v1/stream/windows/ingest",
          dependencies=[Depends(require_role("analyst"))])
def stream_windows_ingest(body: WindowIngestRequest) -> dict:
    try:
        return window_stream.ingest(body.events)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.post("/api/v1/stream/windows/aggregate",
          dependencies=[Depends(require_role("viewer"))])
def stream_windows_aggregate(body: WindowAggregateRequest) -> dict:
    try:
        return window_aggregate(
            body.events, window_type=body.window_type,
            window_seconds=body.window_seconds,
            hop_seconds=body.hop_seconds, gap_seconds=body.gap_seconds,
            allowed_lateness_seconds=body.allowed_lateness_seconds,
            watermark=body.watermark)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.post("/api/v1/stream/windows/simulate",
          dependencies=[Depends(require_role("analyst"))])
def stream_windows_simulate(count: int = 120, seed: int = 42) -> dict:
    result = window_stream.simulate(count=count, seed=seed)
    _publish("stream_windows_simulated",
             {"events": result["simulated_events"]})
    return result

@app.get("/api/v1/graph/fraud-rings/forecast",
         dependencies=[Depends(require_role("viewer"))])
def graph_fraud_ring_forecast(
        windows: int = 4, horizon: int = 2, min_size: int = 3,
        x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    try:
        return {"tenant_id": tenant, **fraud_ring_forecast(
            engine_for(tenant).graph, windows=windows,
            horizon=horizon, min_size=min_size)}
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.get("/api/v1/models/monitoring",
         dependencies=[Depends(require_role("viewer"))])
def models_monitoring(points: int = 24, seed: int = 42,
                      x_tenant_id: str | None = Header(default=None)) -> dict:
    tenant = tenant_of(x_tenant_id)
    try:
        return model_monitoring(model_registry, store,
                                tenant_id=tenant, points=points,
                                seed=seed)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@app.get("/api/v1/incident/timeline",
         dependencies=[Depends(require_role("viewer"))])
def incident_timeline_endpoint(
        account_id: str | None = None, case_id: int | None = None,
        limit: int = 200, format: str = "json",
        x_tenant_id: str | None = Header(default=None)):
    tenant = tenant_of(x_tenant_id)
    try:
        report = incident_timeline(store, tenant,
                                   account_id=account_id,
                                   case_id=case_id, limit=limit)
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    if format == "markdown":
        return PlainTextResponse(report["markdown"],
                                 media_type="text/markdown")
    if format != "json":
        raise HTTPException(422, "format must be json or markdown")
    return report

# --- v1.8.0 Phase 5 Level 5 Final (carried into v1.9.0): unified control
# center, health score, final all-level simulation, executive report ---
def _phase5_center(tenant: str) -> dict:
    return phase5_control_center(
        store, engine_for(tenant).graph, model_registry, stream_broker,
        backpressure_stream, exactly_once_stream, schema_registry,
        window_stream, tenant_id=tenant)

@app.get("/api/v1/phase5/control-center",
         dependencies=[Depends(require_role("viewer"))])
def phase5_control_center_endpoint(
        x_tenant_id: str | None = Header(default=None)) -> dict:
    """Unified read-only Phase 5 control center for one tenant."""
    return _phase5_center(tenant_of(x_tenant_id))

@app.get("/api/v1/phase5/health",
         dependencies=[Depends(require_role("viewer"))])
def phase5_health_endpoint(
        x_tenant_id: str | None = Header(default=None)) -> dict:
    """Stream+graph+model+operations health score (explainable)."""
    tenant = tenant_of(x_tenant_id)
    center = _phase5_center(tenant)
    return {"tenant_id": tenant, "version": center["version"],
            "phase": center["phase"], **center["health"]}

@app.post("/api/v1/phase5/final-simulation",
          dependencies=[Depends(require_role("analyst"))])
def phase5_final_simulation_endpoint(seed: int = 42) -> dict:
    """Final simulation combining every Phase 5 level (isolated)."""
    result = final_phase5_simulation(seed=seed)
    store.audit_entry("system", "phase5_final_simulation",
                      "frontend-upgrade",
                      f"{result['passed']}/{result['total']} checks")
    _publish("phase5_final_simulation",
             {"passed": result["passed"], "total": result["total"],
              "health_score": result["health"]["score"]})
    return result

@app.get("/api/v1/phase5/executive-report",
         dependencies=[Depends(require_role("viewer"))])
def phase5_executive_report_endpoint(
        format: str = "json", run_simulation: bool = True,
        x_tenant_id: str | None = Header(default=None)):
    """Executive Phase 5 report (JSON or Markdown)."""
    tenant = tenant_of(x_tenant_id)
    report = executive_phase5_report(
        store, engine_for(tenant).graph, model_registry,
        stream_broker, backpressure_stream, exactly_once_stream,
        schema_registry, window_stream, tenant_id=tenant,
        run_simulation=run_simulation)
    if format == "markdown":
        return PlainTextResponse(report["markdown"],
                                 media_type="text/markdown")
    if format != "json":
        raise HTTPException(422, "format must be json or markdown")
    return report
