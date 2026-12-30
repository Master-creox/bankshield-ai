"""Phase 5 Upgrade Level 4 (v1.7.0, carried into v2.0.0): stream windowing/aggregation
simulation, fraud-ring risk forecasting, model monitoring dashboard
data, and incident timeline reconstruction.

Synthetic/defensive prototype only. No real Kafka/Flink streaming
platform, bank system, customer, or ML training/serving data is used.
Windowing, forecasts and monitoring series here are transparent
in-process simulations of the real concepts: a forecast is a simple
trend extrapolation over synthetic ring history (never a prediction
about real people), monitoring metrics are seeded synthetic series,
and a reconstructed timeline is an analyst review aid assembled from
this prototype's own synthetic records, never proof of fraud.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import threading
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from .phase5 import fraud_rings
from .phase5_level3 import fraud_ring_evolution

VERSION = "1.7.0"
PHASE = "phase-5-upgrade-level-4"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _checksum(payload) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _parse_ts(value, fallback_offset: float = 0.0) -> float:
    """Event time as epoch seconds. Accepts epoch numbers or ISO strings."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if isinstance(value, str) and value:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except ValueError:
            raise ValueError(f"unparseable timestamp: {value!r}")
    return fallback_offset


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()


# --------------------------------------------------------------------------
# 1. Stream windowing / aggregation simulation
# --------------------------------------------------------------------------
WINDOW_TYPES = {"tumbling", "hopping", "session"}


def _clean_event(raw, index: int) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"event {index} must be an object")
    key = str(raw.get("key") or raw.get("account_id") or "unknown")
    amount = raw.get("amount", 0)
    risk = raw.get("risk_score", 0)
    if not isinstance(amount, (int, float)) or isinstance(amount, bool):
        raise ValueError(f"event {index} amount must be numeric")
    if not isinstance(risk, (int, float)) or isinstance(risk, bool) \
            or not 0 <= risk <= 100:
        raise ValueError(f"event {index} risk_score must be 0..100")
    return {"key": key, "amount": float(amount), "risk_score": float(risk),
            "decision": str(raw.get("decision", "ALLOW")).upper(),
            "channel": str(raw.get("channel", "upi")).lower(),
            "ts": _parse_ts(raw.get("timestamp", raw.get("ts")),
                            fallback_offset=float(index))}


def _aggregate(events: list[dict]) -> dict:
    amounts = [e["amount"] for e in events]
    risks = [e["risk_score"] for e in events]
    decisions = Counter(e["decision"] for e in events)
    return {
        "count": len(events),
        "amount_sum_inr": round(sum(amounts), 2),
        "amount_avg_inr": round(sum(amounts) / len(amounts), 2),
        "amount_max_inr": round(max(amounts), 2),
        "risk_avg": round(sum(risks) / len(risks), 2),
        "risk_max": round(max(risks), 2),
        "blocked": decisions.get("BLOCK", 0),
        "held": decisions.get("HOLD", 0),
        "allowed": decisions.get("ALLOW", 0),
        "channels": dict(sorted(Counter(
            e["channel"] for e in events).items())),
    }


def window_aggregate(events, window_type: str = "tumbling",
                     window_seconds: float = 300,
                     hop_seconds: float | None = None,
                     gap_seconds: float = 120,
                     allowed_lateness_seconds: float = 60,
                     watermark: float | None = None) -> dict:
    """Event-time windowed aggregation simulation.

    - tumbling: fixed non-overlapping windows [start, start+size).
    - hopping: fixed windows advancing by hop (< size = overlap).
    - session: per-key sessions split when the inactivity gap between
      consecutive events exceeds gap_seconds.
    Events arriving with event-time earlier than
    (watermark - allowed_lateness) are late: counted and reported,
    never silently merged into a closed window. With no explicit
    watermark, the max event time is used, so nothing is late unless
    the caller supplies a watermark ahead of some events.
    """
    window_type = str(window_type).lower()
    if window_type not in WINDOW_TYPES:
        raise ValueError(
            f"window_type must be one of {sorted(WINDOW_TYPES)}")
    if window_seconds <= 0 or gap_seconds <= 0 \
            or allowed_lateness_seconds < 0:
        raise ValueError("window/gap seconds must be positive, "
                         "allowed lateness >= 0")
    hop = float(hop_seconds) if hop_seconds else float(window_seconds)
    if hop <= 0:
        raise ValueError("hop_seconds must be positive")
    if window_type == "hopping" and hop > window_seconds:
        raise ValueError("hop_seconds must be <= window_seconds")
    if not isinstance(events, list) or not events:
        raise ValueError("events must be a non-empty list")
    if len(events) > 10000:
        raise ValueError("at most 10000 events per aggregation")
    cleaned = [_clean_event(e, i) for i, e in enumerate(events)]
    wm = float(watermark) if watermark is not None else max(
        e["ts"] for e in cleaned)
    cutoff = wm - allowed_lateness_seconds
    if watermark is not None:
        on_time = [e for e in cleaned if e["ts"] >= cutoff]
        late = [e for e in cleaned if e["ts"] < cutoff]
    else:
        on_time, late = cleaned, []

    windows: list[dict] = []
    if window_type == "session":
        by_key: dict[str, list[dict]] = defaultdict(list)
        for e in on_time:
            by_key[e["key"]].append(e)
        for key in sorted(by_key):
            ordered = sorted(by_key[key], key=lambda e: e["ts"])
            session = [ordered[0]]
            for e in ordered[1:]:
                if e["ts"] - session[-1]["ts"] > gap_seconds:
                    windows.append((key, session[0]["ts"],
                                    session[-1]["ts"], session))
                    session = [e]
                else:
                    session.append(e)
            windows.append((key, session[0]["ts"], session[-1]["ts"],
                            session))
    else:
        buckets: dict[tuple, list[dict]] = defaultdict(list)
        for e in on_time:
            if window_type == "tumbling":
                start = math.floor(e["ts"] / window_seconds) \
                    * window_seconds
                buckets[(e["key"], start)].append(e)
            else:  # hopping: every hop-aligned window covering ts
                latest = math.floor(e["ts"] / hop) * hop
                start = latest
                while start + window_seconds > e["ts"] and start >= 0:
                    buckets[(e["key"], start)].append(e)
                    start -= hop
        for (key, start) in sorted(buckets):
            windows.append((key, start, start + window_seconds,
                            buckets[(key, start)]))

    out = [{"key": key, "window_start": _iso(start),
            "window_end": _iso(end), **_aggregate(evs)}
           for key, start, end, evs in
           sorted(windows, key=lambda w: (w[1], w[0]))]
    result = {
        "window_type": window_type,
        "window_seconds": window_seconds,
        "hop_seconds": hop if window_type == "hopping" else None,
        "gap_seconds": gap_seconds if window_type == "session" else None,
        "watermark": _iso(wm),
        "allowed_lateness_seconds": allowed_lateness_seconds,
        "events_in": len(cleaned),
        "events_aggregated": len(on_time),
        "late_events": len(late),
        "late_event_keys": sorted({e["key"] for e in late}),
        "windows": out,
        "window_count": len(out),
        "simulation": True, "data": "synthetic only",
        "note": ("in-process event-time windowing simulation; no real "
                 "streaming platform. Late events are counted and "
                 "reported, never silently merged."),
    }
    result["checksum"] = _checksum(result)
    return result


class WindowStream:
    """Stateful ingest buffer for the windowing simulation."""

    def __init__(self, capacity: int = 5000) -> None:
        self.capacity = capacity
        self.events: list[dict] = []
        self.lock = threading.Lock()
        self.rejected = 0

    def ingest(self, events) -> dict:
        if not isinstance(events, list) or not events:
            raise ValueError("events must be a non-empty list")
        cleaned = [_clean_event(e, i) for i, e in enumerate(events)]
        with self.lock:
            room = self.capacity - len(self.events)
            accepted = cleaned[:max(0, room)]
            self.events.extend(accepted)
            self.rejected += len(cleaned) - len(accepted)
            return {"accepted": len(accepted),
                    "rejected_capacity": len(cleaned) - len(accepted),
                    "buffered": len(self.events),
                    "capacity": self.capacity,
                    "simulation": True, "data": "synthetic only"}

    def aggregate(self, **kwargs) -> dict:
        with self.lock:
            snapshot = [dict(e, timestamp=e["ts"]) for e in self.events]
        if not snapshot:
            raise ValueError("no events buffered; ingest or simulate first")
        return window_aggregate(snapshot, **kwargs)

    def status(self) -> dict:
        with self.lock:
            return {"buffered_events": len(self.events),
                    "capacity": self.capacity,
                    "rejected_capacity_total": self.rejected,
                    "keys": sorted({e["key"] for e in self.events}),
                    "simulation": True, "data": "synthetic only"}

    def simulate(self, count: int = 120, seed: int = 42) -> dict:
        count = max(1, min(int(count), 2000))
        rng = random.Random(seed)
        base = _now().replace(second=0, microsecond=0).timestamp() \
            - count * 10
        events = []
        for i in range(count):
            suspicious = i % 7 == 0
            events.append({
                "key": f"ACC-{1000 + i % 6}",
                "amount": 95000 if suspicious else rng.randint(200, 8000),
                "risk_score": 92 if suspicious else rng.randint(5, 45),
                "decision": "BLOCK" if suspicious else "ALLOW",
                "channel": rng.choice(["upi", "imps", "card"]),
                "timestamp": base + i * 10})
        ingest = self.ingest(events)
        agg = self.aggregate(window_type="tumbling", window_seconds=300)
        return {"simulated_events": count, "ingest": ingest,
                "tumbling_5m": agg, "simulation": True,
                "data": "synthetic only"}


# --------------------------------------------------------------------------
# 2. Fraud-ring risk forecasting
# --------------------------------------------------------------------------
def forecast_series(values, horizon: int = 1,
                    clamp: tuple | None = None) -> dict:
    """Least-squares linear trend extrapolation (transparent, simple).

    Confidence is a plain function of history length and fit quality;
    with <2 points no trend is invented — the last value is carried
    forward and labelled low confidence.
    """
    if horizon < 1 or horizon > 12:
        raise ValueError("horizon must be 1..12")
    vals = [float(v) for v in values]
    if not vals:
        raise ValueError("values must be non-empty")
    n = len(vals)
    if n == 1:
        slope, intercept, r2 = 0.0, vals[0], 0.0
    else:
        xs = list(range(n))
        mx, my = sum(xs) / n, sum(vals) / n
        denom = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, vals)) / denom
        intercept = my - slope * mx
        ss_tot = sum((y - my) ** 2 for y in vals)
        ss_res = sum((y - (slope * x + intercept)) ** 2
                     for x, y in zip(xs, vals))
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 1.0
    points = []
    for h in range(1, horizon + 1):
        raw = slope * (n - 1 + h) + intercept
        if clamp is not None:
            raw = max(clamp[0], min(clamp[1], raw))
        points.append(round(raw, 2))
    confidence = ("low" if n < 3 else
                  "medium" if n < 5 or r2 < 0.5 else "high")
    return {"history": vals, "slope_per_window": round(slope, 4),
            "fit_r2": round(r2, 4), "horizon": horizon,
            "forecast": points, "confidence": confidence,
            "method": "least-squares linear trend (simulation)"}


def fraud_ring_forecast(graph, windows: int = 4, horizon: int = 2,
                        min_size: int = 3) -> dict:
    """Forecast each tracked ring's size/amount/risk trend.

    History comes from the Level 3 cumulative evolution snapshots;
    current risk comes from the live ring detection. Forecast values
    are trend extrapolations over synthetic history — a planning aid
    for analyst attention, never a prediction about real people.
    """
    if horizon < 1 or horizon > 12:
        raise ValueError("horizon must be 1..12")
    evolution = fraud_ring_evolution(graph, windows=windows,
                                     min_size=min_size)
    current = {tuple(r["members"]): r
               for r in fraud_rings(graph, min_size=min_size)["rings"]}
    forecasts = []
    for tracked in evolution.get("tracked_rings", []):
        history = tracked.get("history", [])
        sizes = [h["size"] for h in history]
        amounts = []
        for snap in evolution.get("snapshots", []):
            match = next((r for r in snap.get("rings", [])
                          if r.get("track_id") == tracked["track_id"]), None)
            if match:
                amounts.append(match.get("internal_amount_inr", 0))
        ring = current.get(tuple(tracked["members"]))
        risk_now = ring["risk_score"] if ring else None
        risk_history = [h["risk_score"] for h in history
                        if isinstance(h.get("risk_score"), (int, float))]
        size_fc = forecast_series(sizes, horizon, clamp=(0, 10000)) \
            if sizes else None
        amount_fc = forecast_series(amounts, horizon, clamp=(0, 10 ** 12)) \
            if amounts else None
        risk_fc = forecast_series(risk_history, horizon, clamp=(0, 100)) \
            if risk_history else None
        trend = "stable"
        if size_fc and size_fc["slope_per_window"] > 0.05:
            trend = "growing"
        elif size_fc and size_fc["slope_per_window"] < -0.05:
            trend = "shrinking"
        forecasts.append({
            "ring_id": tracked["track_id"],
            "members": tracked["members"],
            "current_size": sizes[-1] if sizes else len(tracked["members"]),
            "current_risk_score": risk_now,
            "trend": trend,
            "size_forecast": size_fc,
            "amount_forecast_inr": amount_fc,
            "risk_forecast": risk_fc,
            "risk_history_basis": ("per-window ring risk scores from "
                                   "evolution snapshots"
                                   if risk_history else "unavailable"),
            "recommended_attention": (
                "priority review" if trend == "growing"
                and (risk_now or 0) >= 70 else
                "watch" if trend == "growing" else "routine"),
        })
    result = {
        "windows": windows, "horizon": horizon,
        "forecasts": forecasts, "ring_count": len(forecasts),
        "simulation": True, "data": "synthetic only",
        "note": ("linear-trend extrapolation over synthetic ring "
                 "history; analyst planning aid, not proof and not a "
                 "prediction about real people"),
    }
    result["checksum"] = _checksum(result)
    return result


# --------------------------------------------------------------------------
# 3. Model monitoring dashboard data
# --------------------------------------------------------------------------
def _psi(expected: list[float], actual: list[float]) -> float:
    """Population Stability Index over two binned distributions."""
    total = 0.0
    for e, a in zip(expected, actual):
        e = max(e, 0.0001)
        a = max(a, 0.0001)
        total += (a - e) * math.log(a / e)
    return round(total, 4)


def model_monitoring(registry, store=None, tenant_id: str = "default-bank",
                     points: int = 24, seed: int = 42) -> dict:
    """Monitoring dashboard data for every registered model.

    Series are seeded synthetic simulations anchored on each champion's
    registered metrics (precision/recall/F1 drift, latency, throughput,
    error rate, feature PSI). Live decision mix from the store is
    reported separately and labelled as prototype traffic. Threshold
    breaches become monitoring alerts; nothing auto-retrains or
    auto-promotes.
    """
    if points < 2 or points > 168:
        raise ValueError("points must be 2..168")
    rng = random.Random(seed)
    models_out = []
    alerts = []
    for name in sorted(registry.models):
        versions = registry.models[name]
        champion = next((r for r in versions.values()
                         if r["stage"] == "champion"), None)
        if champion is None:
            continue
        base = champion["metrics"]
        # Deterministic per-model drift so dashboards are stable.
        drift_total = {"isolation-forest": 0.02,
                       "graph-risk": 0.065}.get(name, 0.03)
        series = []
        for i in range(points):
            frac = i / (points - 1)
            wobble = rng.uniform(-0.004, 0.004)
            f1 = max(0.0, min(1.0, base.get("f1", 0) - drift_total * frac
                              + wobble))
            series.append({
                "point": i,
                "precision": round(max(0.0, min(1.0,
                    base.get("precision", 0) - drift_total * 0.8 * frac
                    + wobble)), 4),
                "recall": round(max(0.0, min(1.0,
                    base.get("recall", 0) - drift_total * 1.1 * frac
                    + wobble)), 4),
                "f1": round(f1, 4),
                "latency_p50_ms": round(18 + 6 * frac
                                        + rng.uniform(-2, 2), 2),
                "latency_p95_ms": round(55 + 25 * frac
                                        + rng.uniform(-6, 6), 2),
                "throughput_per_min": round(420 - 40 * frac
                                            + rng.uniform(-15, 15)),
                "error_rate": round(max(0.0, 0.002 + 0.006 * frac
                                        + rng.uniform(-0.001, 0.001)), 4),
            })
        expected = [0.5, 0.3, 0.15, 0.05]
        actual = [0.5 - 0.10 * (drift_total / 0.065 if drift_total else 0),
                  0.3, 0.15 + 0.06 * (drift_total / 0.065
                                       if drift_total else 0),
                  0.05 + 0.04 * (drift_total / 0.065
                                 if drift_total else 0)]
        psi = _psi(expected, actual)
        f1_drop = round(base.get("f1", 0) - series[-1]["f1"], 4)
        health = "healthy"
        reasons = []
        if f1_drop >= 0.05:
            health = "degraded"
            reasons.append(f"F1 drop {f1_drop} >= 0.05 threshold")
        if psi >= 0.25:
            health = "degraded"
            reasons.append(f"feature PSI {psi} >= 0.25 (major shift)")
        elif psi >= 0.1 and health == "healthy":
            health = "watch"
            reasons.append(f"feature PSI {psi} >= 0.1 (moderate shift)")
        if series[-1]["error_rate"] >= 0.01:
            health = "degraded"
            reasons.append("error rate >= 1%")
        if health != "healthy":
            alerts.append({"model": name, "health": health,
                           "reasons": reasons,
                           "action": "analyst review; no auto-retrain, "
                                     "no auto-promotion"})
        models_out.append({
            "name": name, "champion_version": champion["version"],
            "baseline_metrics": base, "health": health,
            "health_reasons": reasons,
            "f1_drop": f1_drop, "feature_psi": psi,
            "psi_band": ("major shift" if psi >= 0.25 else
                         "moderate shift" if psi >= 0.1 else "stable"),
            "latest": series[-1], "series": series,
        })
    traffic = None
    if store is not None:
        stats = store.stats(tenant_id)
        traffic = {"tenant_id": tenant_id, **stats,
                   "basis": "this prototype's synthetic decisions"}
    result = {
        "models": models_out, "model_count": len(models_out),
        "monitoring_alerts": alerts, "points": points,
        "prototype_traffic": traffic,
        "thresholds": {"f1_drop_degraded": 0.05, "psi_watch": 0.1,
                       "psi_major": 0.25, "error_rate_degraded": 0.01},
        "simulation": True, "data": "synthetic only",
        "note": ("seeded synthetic monitoring series anchored on "
                 "registered metrics; no real model serving traffic. "
                 "Alerts need analyst review — nothing auto-retrains "
                 "or auto-promotes."),
    }
    result["checksum"] = _checksum(result)
    return result


# --------------------------------------------------------------------------
# 4. Incident timeline reconstruction
# --------------------------------------------------------------------------
_PHASE_RULES = [
    ("containment", ("freeze", "frozen", "block", "confirm_fraud",
                     "confirmed_fraud")),
    ("resolution", ("release", "released", "close", "closed")),
    ("escalation", ("escalate", "escalated", "assign", "case_create",
                    "case_link")),
    ("detection", ("decision", "alert", "hold", "step_up")),
]


def _classify(kind: str, detail: str) -> str:
    text = f"{kind} {detail}".lower()
    for phase, needles in _PHASE_RULES:
        if any(n in text for n in needles):
            return phase
    return "activity"


def incident_timeline(store, tenant_id: str = "default-bank",
                      account_id: str | None = None,
                      case_id: int | None = None,
                      limit: int = 200) -> dict:
    """Reconstruct one incident timeline from prototype records.

    Merges decisions, alerts (with notes), cases and audit entries for
    a tenant — optionally narrowed to one account or one case — into a
    single chronological, phase-classified timeline with inter-event
    gaps and a duration summary. Tenant isolation is strict: records
    from other tenants never enter the timeline.
    """
    limit = max(1, min(int(limit), 1000))
    case = None
    case_alert_ids: set[int] = set()
    if case_id is not None:
        case = store.case_detail(case_id, tenant_id)
        if case is None:
            raise ValueError("case not found for tenant")
        case_alert_ids = {a["id"] for a in case.get("alerts", [])}
        if account_id is None:
            account_id = case.get("account_id")

    events: list[dict] = []

    def add(ts, kind, summary, detail="", account=None, ref=None):
        if not ts:
            return
        events.append({"timestamp": ts, "kind": kind,
                       "phase": _classify(kind, f"{summary} {detail}"),
                       "summary": summary, "detail": detail,
                       "account_id": account, "ref": ref})

    for d in store.recent_decisions(limit=500, tenant_id=tenant_id):
        if account_id and d.get("account_id") != account_id:
            continue
        if case_alert_ids and d.get("decision") not in ("HOLD", "BLOCK"):
            continue
        add(d.get("ts"), "decision",
            f"{d.get('decision')} score {d.get('score')} "
            f"amount INR {d.get('amount')}",
            detail=str(d.get("decision", "")),
            account=d.get("account_id"),
            ref=d.get("transaction_id"))

    for a in store.alerts(tenant_id=tenant_id, limit=500):
        if case_alert_ids and a["id"] not in case_alert_ids:
            continue
        if account_id and a.get("account_id") != account_id:
            continue
        add(a.get("ts"), "alert",
            f"alert #{a['id']} {a.get('type')} {a.get('severity')} "
            f"{a.get('priority')} status {a.get('status')}",
            detail=str(a.get("status", "")),
            account=a.get("account_id"), ref=f"alert:{a['id']}")
        detail = store.alert_detail(a["id"], tenant_id) or {}
        for note in detail.get("notes", []):
            add(note.get("ts"), "alert_note",
                f"note on alert #{a['id']} by {note.get('actor')}",
                detail=str(note.get("note", ""))[:200],
                account=a.get("account_id"), ref=f"alert:{a['id']}")
        if a.get("updated_ts") and a["updated_ts"] != a.get("ts"):
            add(a["updated_ts"], "alert_update",
                f"alert #{a['id']} updated to {a.get('status')}"
                + (f" by {a['analyst_action']}"
                   if a.get("analyst_action") else ""),
                detail=str(a.get("analyst_action") or a.get("status", "")),
                account=a.get("account_id"), ref=f"alert:{a['id']}")

    cases = [case] if case else store.cases(tenant_id=tenant_id)
    for c in cases:
        if account_id and c.get("account_id") not in (account_id, None) \
                and case is None:
            continue
        add(c.get("created_ts"), "case_create",
            f"case #{c['id']} created: {c.get('title')}",
            detail="case_create", account=c.get("account_id"),
            ref=f"case:{c['id']}")
        if c.get("updated_ts") and c["updated_ts"] != c.get("created_ts"):
            add(c["updated_ts"], "case_update",
                f"case #{c['id']} {c.get('status')} "
                f"priority {c.get('priority')}",
                detail=str(c.get("status", "")),
                account=c.get("account_id"), ref=f"case:{c['id']}")

    for entry in store.audit(limit=500):
        entity = str(entry.get("entity", ""))
        if case_id is not None and entity not in (
                f"case:{case_id}",) and not (
                entity.startswith("alert:")
                and int(entity.split(":")[1]) in case_alert_ids
                if entity.split(":")[1].isdigit() else False):
            continue
        if account_id and account_id not in str(entry.get("detail", "")) \
                and case_id is None and entity.startswith("alert:"):
            continue
        add(entry.get("ts"), "audit",
            f"{entry.get('actor')} {entry.get('action')} {entity}",
            detail=str(entry.get("action", "")),
            account=account_id, ref=entity)

    events.sort(key=lambda e: (e["timestamp"], e["kind"]))
    events = events[-limit:]
    gaps = []
    for prev, cur in zip(events, events[1:]):
        try:
            delta = (datetime.fromisoformat(cur["timestamp"])
                     - datetime.fromisoformat(prev["timestamp"])
                     ).total_seconds()
        except (ValueError, TypeError):
            delta = None
        cur["gap_from_previous_seconds"] = delta
        if delta is not None:
            gaps.append(delta)
    if events:
        events[0]["gap_from_previous_seconds"] = None
    duration = None
    if len(events) >= 2:
        try:
            duration = (datetime.fromisoformat(events[-1]["timestamp"])
                        - datetime.fromisoformat(events[0]["timestamp"])
                        ).total_seconds()
        except (ValueError, TypeError):
            duration = None
    phases = Counter(e["phase"] for e in events)
    result = {
        "tenant_id": tenant_id, "account_id": account_id,
        "case_id": case_id,
        "events": events, "event_count": len(events),
        "phases": dict(sorted(phases.items())),
        "first_event_at": events[0]["timestamp"] if events else None,
        "last_event_at": events[-1]["timestamp"] if events else None,
        "duration_seconds": duration,
        "max_gap_seconds": max(gaps) if gaps else None,
        "simulation": True, "data": "synthetic only",
        "note": ("reconstructed from this prototype's synthetic "
                 "decisions/alerts/cases/audit records, tenant-scoped; "
                 "analyst review aid, not proof of fraud"),
    }
    result["markdown"] = timeline_markdown(result)
    result["checksum"] = _checksum(
        {k: v for k, v in result.items() if k != "markdown"})
    return result


def timeline_markdown(timeline: dict) -> str:
    lines = [
        "# Incident timeline (reconstructed, synthetic data only)",
        "",
        f"- Tenant: {timeline['tenant_id']}",
        f"- Account: {timeline.get('account_id') or 'all'}",
        f"- Case: {timeline.get('case_id') or 'all'}",
        f"- Events: {timeline['event_count']}",
        f"- Window: {timeline.get('first_event_at')} → "
        f"{timeline.get('last_event_at')}",
        "",
        "| Time | Phase | Kind | Summary |",
        "|---|---|---|---|",
    ]
    for e in timeline["events"]:
        summary = str(e["summary"]).replace("|", "/")
        lines.append(f"| {e['timestamp']} | {e['phase']} | "
                     f"{e['kind']} | {summary} |")
    lines += ["", "_Analyst review aid from synthetic prototype "
              "records; not proof of fraud._"]
    return "\n".join(lines) + "\n"
