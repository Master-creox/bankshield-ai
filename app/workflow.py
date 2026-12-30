"""Analyst workflow helpers (v1.1.0): i18n labels, filter matching,
export-schedule simulation. Synthetic-data prototype only.

Hindi labels use Roman script (Hinglish) so every analyst on the team
can read them; no Devanagari is required to use the dashboard.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

LABELS = {
    "en": {
        "title": "BankShield AI — SOC Dashboard",
        "subtitle": "Real-time bank fraud firewall — defensive prototype · synthetic data only",
        "score_distribution": "Score distribution",
        "top_signals": "Top signals",
        "alert_queue": "Analyst alert queue",
        "recent_decisions": "Recent decisions",
        "run_demo": "Run 1,113-transaction attack simulation",
        "bulk_action": "Bulk action on selected alerts",
        "saved_filters": "Saved filters",
        "export_schedules": "Export schedules (simulation)",
        "language": "Language",
        "select_all": "Select all alerts",
        "apply": "Apply",
        "save_filter": "Save filter",
        "schedule_export": "Schedule export",
        "skip_to_alerts": "Skip to alert queue",
        "prototype_note": "Prototype only: all data is synthetic, no real bank system is connected.",
        "overview": "Overview", "live_charts": "Live charts",
        "fraud_ring_graph": "Fraud ring graph",
        "model_monitoring": "Model monitoring",
        "health_score": "Health score",
        "search_alerts": "Search alerts by account, status, priority",
        "professional_frontend": "Professional frontend — 8 layers",
        "design_system": "Layer 1 · Design system",
        "layout_navigation": "Layer 2 · Layout & navigation",
        "kpi_overview": "Layer 3 · KPI overview",
        "live_feed": "Layer 4 · Live charts & feed",
        "alert_cases": "Layer 5 · Alerts & cases",
        "fraud_graph": "Layer 6 · Fraud graph & rings",
        "explainability": "Layer 7 · Models & explainability",
        "executive_compliance": "Layer 8 · Executive & compliance",
        "compliance_mapping": "Compliance mapping (not certification)",
        "executive_summary": "Executive summary",
        "alert_correlation": "Alert correlation",
        "ring_forecast": "Ring evolution & forecast",
    },
    "hi": {
        "title": "BankShield AI — SOC Dashboard",
        "subtitle": "Real-time bank fraud firewall — defensive prototype · sirf synthetic data",
        "score_distribution": "Score distribution",
        "top_signals": "Sabse bade signals",
        "alert_queue": "Analyst alert queue",
        "recent_decisions": "Haal ke faisle",
        "run_demo": "1,113-transaction attack simulation chalao",
        "bulk_action": "Chune hue alerts par bulk action",
        "saved_filters": "Saved filters",
        "export_schedules": "Export schedules (simulation)",
        "language": "Bhasha",
        "select_all": "Saare alerts chuno",
        "apply": "Lagao",
        "save_filter": "Filter save karo",
        "schedule_export": "Export schedule karo",
        "skip_to_alerts": "Alert queue par jao",
        "prototype_note": "Sirf prototype: saara data synthetic hai, koi asli bank system juda nahi hai.",
        "overview": "Overview", "live_charts": "Live charts",
        "fraud_ring_graph": "Fraud ring graph",
        "model_monitoring": "Model monitoring",
        "health_score": "Health score",
        "search_alerts": "Account, status ya priority se alerts khojo",
        "professional_frontend": "Professional frontend — 8 layers",
        "design_system": "Layer 1 · Design system",
        "layout_navigation": "Layer 2 · Layout aur navigation",
        "kpi_overview": "Layer 3 · KPI overview",
        "live_feed": "Layer 4 · Live charts aur feed",
        "alert_cases": "Layer 5 · Alerts aur cases",
        "fraud_graph": "Layer 6 · Fraud graph aur rings",
        "explainability": "Layer 7 · Models aur explainability",
        "executive_compliance": "Layer 8 · Executive aur compliance",
        "compliance_mapping": "Compliance mapping (certification nahi)",
        "executive_summary": "Executive summary",
        "alert_correlation": "Alert correlation",
        "ring_forecast": "Ring evolution aur forecast",
    },
}

FILTER_KEYS = ("status", "priority", "severity", "assignee",
               "account_contains", "sla_breached_only")
CADENCES = {"hourly": timedelta(hours=1), "daily": timedelta(days=1),
            "weekly": timedelta(weeks=1)}
EXPORT_FORMATS = ("json", "md", "pdf")


def labels(lang: str = "en") -> dict:
    lang = (lang or "en").lower()
    if lang not in LABELS:
        raise ValueError(f"unsupported language {lang}; use en or hi")
    return {"lang": lang, "script": "latin", "labels": LABELS[lang],
            "available": sorted(LABELS)}


def clean_criteria(raw: dict | None) -> dict:
    raw = raw or {}
    unknown = set(raw) - set(FILTER_KEYS)
    if unknown:
        raise ValueError(f"unknown filter keys: {sorted(unknown)}")
    out = {}
    for key in FILTER_KEYS:
        value = raw.get(key)
        if value in (None, "", False):
            continue
        out[key] = True if key == "sla_breached_only" else str(value)[:120]
    return out


def alert_matches(alert: dict, criteria: dict, now_iso: str) -> bool:
    for key, value in criteria.items():
        if key == "account_contains":
            if value.lower() not in str(alert.get("account_id", "")).lower():
                return False
        elif key == "sla_breached_only":
            breached = bool(alert.get("sla_due")
                            and alert.get("status") == "OPEN"
                            and alert["sla_due"] < now_iso)
            if not breached:
                return False
        elif str(alert.get(key) or "") != value:
            return False
    return True


def next_run(cadence: str, after: datetime | None = None) -> str:
    if cadence not in CADENCES:
        raise ValueError(f"unknown cadence {cadence}; use {sorted(CADENCES)}")
    base = after or datetime.now(timezone.utc)
    return (base + CADENCES[cadence]).isoformat()


def simulate_export(schedule: dict, alerts: list[dict],
                    decisions: list[dict]) -> dict:
    """Build a simulated export summary. Nothing is emailed, uploaded
    or written to disk — the run record + checksum are the deliverable,
    labelled simulation everywhere it surfaces."""
    payload = {"schedule_id": schedule.get("id"),
               "format": schedule.get("format"),
               "alert_ids": [a["id"] for a in alerts],
               "decision_count": len(decisions),
               "generated_at": datetime.now(timezone.utc).isoformat(),
               "simulation": True, "delivered": False,
               "note": "simulated export — no file sent, no email, "
                       "synthetic data only"}
    canonical = json.dumps(payload, sort_keys=True).encode()
    payload["checksum_sha256"] = hashlib.sha256(canonical).hexdigest()
    payload["alert_count"] = len(alerts)
    return payload
