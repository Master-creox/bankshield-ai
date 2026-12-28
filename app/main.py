"""BankShield AI — FastAPI core (Phase 1 MVP).

Defensive prototype. Synthetic data only. No real bank system is
connected, scanned or touched.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .dashboard import DASHBOARD_HTML
from .engine import AccountProfile, RiskEngine, TxnEvent
from .generator import corporate_profile, retail_profile, run_demo
from .store import Store

app = FastAPI(title="BankShield AI", version="0.1.0",
              description="Real-time bank fraud firewall prototype — synthetic data only.")

engine = RiskEngine()
store = Store(os.environ.get("BANKSHIELD_DB", ":memory:"))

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
    action: str  # release | confirm_fraud | freeze
    actor: str = "analyst"


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return DASHBOARD_HTML


@app.get("/api/v1/health")
def health() -> dict:
    return {"status": "ok", "service": "bankshield-ai", "version": "0.1.0",
            "data": "synthetic only", "prototype": True}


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
        headless_browser=event.headless_browser)
    return {"account_id": event.account_id, **result}


@app.post("/api/v1/transactions/score")
def score_transaction(event: TransactionEvent) -> dict:
    txn = TxnEvent(ts=datetime.now(timezone.utc), **event.model_dump())
    result = engine.score_transaction(txn, profile_for(event.from_account))
    store.save_decision(event.transaction_id, event.from_account, event.amount,
                        result["score"], result["decision"], result["signals"])
    return {"transaction_id": event.transaction_id, **result}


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


@app.get("/api/v1/alerts")
def list_alerts(status: str | None = None) -> list:
    return store.alerts(status)


@app.post("/api/v1/alerts/{alert_id}/action")
def alert_action(alert_id: int, body: AlertAction) -> dict:
    if body.action not in ("release", "confirm_fraud", "freeze"):
        raise HTTPException(422, "action must be release, confirm_fraud or freeze")
    updated = store.alert_action(alert_id, body.action, body.actor)
    if updated is None:
        raise HTTPException(404, "alert not found")
    return updated


@app.get("/api/v1/accounts/{account_id}/risk")
def account_risk(account_id: str) -> dict:
    profile = profile_for(account_id)
    recent = [d for d in store.recent_decisions(100) if d["account_id"] == account_id][:10]
    return {"account_id": account_id, "type": profile.account_type,
            "median_amount": profile.median_amount,
            "daily_amount_norm": profile.daily_amount_norm,
            "recent_decisions": recent}


@app.get("/api/v1/graph/mule-suspects")
def mule_suspects() -> list:
    return [{"payee_account": payee, "distinct_senders": len(senders)}
            for payee, senders in sorted(engine.payee_senders.items(),
                                         key=lambda kv: -len(kv[1]))
            if len(senders) >= 5]


@app.get("/api/v1/stats")
def stats() -> dict:
    return store.stats()


@app.get("/api/v1/decisions")
def decisions(limit: int = 20) -> list:
    return store.recent_decisions(min(limit, 100))


@app.post("/api/v1/demo/run")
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
    return result
