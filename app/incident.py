"""Incident report export — JSON + Markdown draft (v0.3).

A draft for analyst/regulator-style reporting, generated from synthetic
prototype data. It is NOT a legal/compliance filing and makes no
compliance claims; a human must review before any real use.
"""
from __future__ import annotations
from datetime import datetime, timezone

def build_incident_report(store, engine, version: str = "0.7.0") -> dict:
    stats = store.stats()
    alerts = store.alerts()[:50]
    decisions = store.recent_decisions(50)
    return {
        "report": "BankShield AI incident report (draft)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": version,
        "data": "synthetic only — prototype, no real bank data",
        "disclaimer": "Draft only. Not a legal or compliance filing. Human review required.",
        "summary": stats,
        "top_signals": store.series()["top_signals"],
        "alerts": alerts,
        "recent_decisions": decisions,
        "mule_suspects": engine.graph.suspects(),
        "audit": store.audit(50),
        "webhook_deliveries": store.webhook_deliveries(20),
        "recommended_actions": [
            "Freeze beneficiary accounts linked to P1 alerts pending review",
            "Force password reset + session revocation for compromised accounts",
            "Call-back verification for held corporate transactions",
            "Preserve logs/evidence; report via official channels (1930 / cybercrime.gov.in for customers)",
        ],
    }

def incident_markdown(report: dict) -> str:
    s = report["summary"]
    lines = [
        "# BankShield AI — Incident Report (Draft)", "",
        f"- Generated: {report['generated_at']}",
        f"- Version: {report['version']}",
        f"- Data: {report['data']}",
        f"- Disclaimer: {report['disclaimer']}", "",
        "## Summary", "",
        f"- Scored: {s.get('total',0)} · Allowed: {s.get('allowed',0)} · "
        f"Step-up: {s.get('step_up',0)} · Held: {s.get('held',0)} · Blocked: {s.get('blocked',0)}",
        f"- Open alerts: {s.get('open_alerts',0)} (P1: {s.get('p1_alerts',0)})",
        f"- Protected amount (synthetic): Rs.{float(s.get('protected',0)):,.0f}", "",
        "## Top signals", "",
    ]
    lines += [f"- `{t['rule']}` × {t['count']}" for t in report["top_signals"]] or ["- none"]
    lines += ["", "## Alerts", ""]
    lines += [f"- #{a['id']} {a['severity']}/{a.get('priority','P2')} {a['status']} "
              f"account={a['account_id']} txn={a['transaction_id']}"
              for a in report["alerts"]] or ["- none"]
    lines += ["", "## Mule suspects", ""]
    lines += [f"- {m['account']} risk={m['risk_score']} reasons={'; '.join(m.get('reasons',[]))}"
              for m in report["mule_suspects"]] or ["- none"]
    lines += ["", "## Recommended actions", ""]
    lines += [f"- {a}" for a in report["recommended_actions"]]
    lines += ["", "_Synthetic prototype data only. No real bank system was touched._", ""]
    return "\n".join(lines)
