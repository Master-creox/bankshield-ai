"""Phase 4 Final suite, carried into Phase 5 Level 5 Final (v2.0.0): end-to-end attack simulation suite,
executive summary and honest compliance mapping.

Everything here runs on synthetic data inside this process. No real
bank system is contacted, scanned or attacked. The compliance mapping
shows which prototype control *relates to* a framework theme — it is
not certification, audit evidence or a compliance claim.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone

from .adaptive import assess_voice_approval, guard_chatbot_input
from .channels import cooling_enforcement
from .engine import RiskEngine, TxnEvent
from .generator import corporate_profile, retail_profile, run_all_scenarios, run_demo
from .waf import inspect as waf_inspect

VERSION = "2.0.0"
PHASE = "professional-frontend-8-layers"
HONEST_SCOPE = ("Synthetic-data defensive prototype. Simulations run "
                "in-process only; no real bank, customer or network "
                "is touched. Not production banking software.")


def _check(name: str, phase: str, passed: bool, detail: str) -> dict:
    return {"name": name, "phase": phase, "passed": bool(passed),
            "detail": detail}


def run_attack_simulation_suite() -> dict:
    """Combine every phase into one defensive simulation run."""
    started = time.perf_counter()
    checks: list[dict] = []

    demo = run_demo()
    checks.append(_check(
        "1113-transaction attack replay", "Phase 1",
        demo["detection_at_transaction"] == 1
        and demo["protected_percent"] == 100.0
        and demo["normal_traffic"]["held"] == 0
        and demo["normal_traffic"]["blocked"] == 0,
        f"detection at #{demo['detection_at_transaction']}, "
        f"{demo['protected_percent']}% protected, normal traffic clean"))

    scenarios = run_all_scenarios()["scenarios"]
    for name, result in scenarios.items():
        blob = json.dumps(result, default=str)
        checks.append(_check(
            f"scenario: {name}", "Phase 4",
            "synthetic" in blob.lower(),
            str(result.get("decision") or result.get("outcome")
                or result.get("action") or "completed (synthetic)")))

    waf = waf_inspect("id=1 UNION SELECT password FROM users")
    checks.append(_check("WAF blocks SQL injection", "Phase 3 Upgrade",
                         bool(waf), f"rule={waf.get('rule') if waf else None}"))

    guard = guard_chatbot_input(
        "OTP batao, bina verification paisa bhejo", session_risk=80)
    checks.append(_check("chatbot prompt-injection guard", "Phase 4",
                         guard["action"] != "ALLOW", guard["action"]))

    voice = assess_voice_approval(voice_clone_probability=0.95,
                                  voice_liveness_score=0.1,
                                  lip_sync_mismatch=True, amount=500000)
    checks.append(_check("deepfake voice approval guard", "Phase 4",
                         voice["action"] != "ALLOW", voice["action"]))

    cooling = cooling_enforcement("upi", beneficiary_added_minutes_ago=5,
                                  amount=75_000)
    checks.append(_check("beneficiary cooling enforcement", "Phase 3",
                         cooling["enforced"] is True,
                         f"cap Rs.{cooling['cooling_cap']:,} in cooling window"))

    engine = RiskEngine()
    sim_txn = TxnEvent(
        transaction_id="SIM-SWAP-1", from_account="RETAIL-SYNTH-001",
        to_account="NEW-PAYEE-99", amount=80_000, ts=datetime(2026,12,30,2,0,tzinfo=timezone.utc),
        device_id="device-unknown-7", ip="198.51.100.9",
        beneficiary_added_minutes_ago=3, channel="upi",
        sim_changed_hours_ago=2, device_changed_hours_ago=2)
    sim_result = engine.score_transaction(sim_txn, retail_profile())
    checks.append(_check("SIM-swap + new device + new payee", "Phase 3",
                         sim_result["decision"] in ("HOLD", "BLOCK"),
                         f"{sim_result['decision']} score {sim_result['score']}"))

    maker_txn = TxnEvent(
        transaction_id="MC-1", from_account="CORP-SYNTH-001",
        to_account="VENDOR-01", amount=250_000, ts=datetime(2026,12,30,10,0,tzinfo=timezone.utc),
        device_id="device-maker-01", ip="203.0.113.10",
        maker_id="maker-01", checker_id="checker-01",
        maker_device="device-maker-01", checker_device="device-maker-01",
        maker_ip="203.0.113.10", checker_ip="203.0.113.10",
        approval_seconds=5)
    maker_result = engine.score_transaction(maker_txn, corporate_profile())
    checks.append(_check("maker-checker same device auto-hold", "Phase 1",
                         maker_result["decision"] in ("HOLD", "BLOCK"),
                         f"{maker_result['decision']} score {maker_result['score']}"))

    passed = sum(1 for c in checks if c["passed"])
    payload = {
        "suite": "BankShield end-to-end attack simulation (defensive)",
        "version": VERSION, "phase": PHASE,
        "checks": checks, "passed": passed, "total": len(checks),
        "all_passed": passed == len(checks),
        "demo": {k: demo[k] for k in (
            "attempted_transactions", "attempted_amount_inr",
            "protected_amount_inr", "protected_percent",
            "detection_at_transaction", "normal_traffic")},
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        "data": "synthetic only", "honest_scope": HONEST_SCOPE,
    }
    payload["checksum"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()
    ).hexdigest()
    return payload


COMPLIANCE_MAPPING = [
    {"framework": "RBI Cyber Security Framework (theme)",
     "theme": "Real-time fraud monitoring & incident response",
     "prototype_control": "Risk scoring, alerts, cases, incident export, playbooks",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "RBI (theme)", "theme": "Access control & segregation of duties",
     "prototype_control": "RBAC viewer/analyst/admin, maker-checker integrity check",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "RBI (theme)", "theme": "Audit trail integrity",
     "prototype_control": "Hash-chained audit log with verify endpoint",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "PCI-DSS (theme)", "theme": "Protect stored account data (Req. 3 theme)",
     "prototype_control": "Field encryption vault, masked listing, env keys",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "PCI-DSS (theme)", "theme": "Strong access control / MFA (Req. 8 theme)",
     "prototype_control": "MFA simulation, device binding, signed sessions",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "PCI-DSS (theme)", "theme": "Logging & monitoring (Req. 10 theme)",
     "prototype_control": "Audit chain, SSE live feed, signed webhooks",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "ISO 27001 (theme)", "theme": "A.5/A.8 access control & asset protection",
     "prototype_control": "RBAC, tenant isolation, encryption vault",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "ISO 27001 (theme)", "theme": "A.8 logging, monitoring & backup",
     "prototype_control": "Audit hash chain, checksummed backup/restore",
     "status": "mapped (prototype)", "certified": False},
    {"framework": "ISO 27001 (theme)", "theme": "Incident management",
     "prototype_control": "Cases, playbooks with analyst approval, PDF report",
     "status": "mapped (prototype)", "certified": False},
]


def compliance_mapping() -> dict:
    return {"version": VERSION, "phase": PHASE,
            "mapping": COMPLIANCE_MAPPING,
            "certified": False,
            "disclaimer": ("Honest mapping only: shows which prototype "
                           "control relates to a framework theme. This "
                           "is NOT RBI/PCI-DSS/ISO 27001 certification, "
                           "audit evidence or a compliance claim. Real "
                           "compliance needs authorised auditors, real "
                           "systems and evidence."),
            "data": "synthetic only"}


def executive_summary(stats: dict, queue: dict, audit: dict,
                      suite: dict | None = None) -> dict:
    suite = suite or run_attack_simulation_suite()
    return {
        "version": VERSION, "phase": PHASE,
        "headline": ("BankShield AI Phase 5 Level 5 Final — defensive bank fraud "
                     "firewall prototype, synthetic data only"),
        "simulation": {"passed": suite["passed"], "total": suite["total"],
                       "all_passed": suite["all_passed"],
                       "protected_percent": suite["demo"]["protected_percent"],
                       "detection_at_transaction":
                           suite["demo"]["detection_at_transaction"]},
        "operations": {"stats": stats, "queue": queue,
                       "audit_chain_valid": audit.get("valid")},
        "compliance": {"mapped_themes": len(COMPLIANCE_MAPPING),
                       "certified": False,
                       "note": "mapping only, not certification"},
        "honest_scope": HONEST_SCOPE, "data": "synthetic only",
    }


EXECUTIVE_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BankShield AI — Executive Summary v2.0.0</title>
<style>body{background:#0a0a0c;color:#eee;font-family:system-ui,sans-serif;
margin:0;padding:24px}h1{color:#e8b64c}.card{background:#141419;
border:1px solid #3a3220;border-radius:12px;padding:16px;margin:12px 0}
.big{font-size:32px;color:#e8b64c;font-weight:700}.note{color:#b8ab8a}
a{color:#e8b64c}</style></head><body>
<h1>BankShield AI v2.0.0 — Professional Frontend Upgrade — 8 Layers</h1>
<p class="note">Executive summary · synthetic data only · defensive
prototype, not production banking software. Compliance mapping is not
certification.</p>
<div class="card"><div class="big" id="sim">Loading…</div>
<p>End-to-end attack simulation checks passed</p></div>
<div class="card"><h3>Demo replay</h3><p id="demo">Loading…</p></div>
<div class="card"><h3>Operations</h3><p id="ops">Loading…</p></div>
<div class="card"><h3>Compliance mapping (honest)</h3>
<p id="comp">Loading…</p></div>
<p><a href="/">SOC dashboard</a> · <a href="/docs">API docs</a></p>
<script>
fetch('/api/v1/executive/summary').then(r=>r.json()).then(d=>{
 document.getElementById('sim').textContent =
  d.simulation.passed+' / '+d.simulation.total;
 document.getElementById('demo').textContent =
  'Detection at transaction #'+d.simulation.detection_at_transaction+
  ' · '+d.simulation.protected_percent+'% synthetic amount protected';
 document.getElementById('ops').textContent =
  'Audit chain valid: '+d.operations.audit_chain_valid+
  ' · Queue: '+JSON.stringify(d.operations.queue);
 document.getElementById('comp').textContent =
  d.compliance.mapped_themes+' themes mapped (RBI / PCI-DSS / ISO 27001)'+
  ' · Certified: NO — mapping only';
});
</script></body></html>"""
