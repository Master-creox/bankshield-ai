"""Phase 5 Level 5 Final (v1.8.0, carried into v2.0.0): unified Phase 5
control center, stream+graph+model health score, final simulation
combining every Phase 5 level, and executive Phase 5 report.

Synthetic/defensive prototype only. Every input here is this
prototype's own synthetic state or a seeded in-process simulation:
no real Kafka/Flink platform, bank system, customer, or ML
training/serving data is used. The health score is a transparent
operational indicator for analyst attention — it is not a safety
certification, not proof of fraud, and not a prediction about real
people. Nothing here auto-retrains, auto-promotes, or auto-acts;
recommended actions always need a human analyst decision.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timedelta, timezone

from .graph import MuleGraph
from .phase5 import ModelRegistry, StreamBroker, fraud_rings
from .phase5_upgrade import (BackpressureStream, ab_test_simulation,
                             correlate_alerts, fraud_ring_visualization)
from .phase5_level2 import (ExactlyOnceStream, explain_features,
                            ring_case_link_plan, sla_escalation_plan)
from .phase5_level3 import (SchemaRegistry, fairness_audit,
                            fraud_ring_evolution, shift_handover_report)
from .phase5_level4 import (WindowStream, fraud_ring_forecast,
                            incident_timeline, model_monitoring)

VERSION = "2.0.0"
PHASE = "professional-frontend-8-layers"
RELEASE = "Professional Frontend Upgrade — 8 Layers"

LEVELS = [
    {"level": "Phase 5 (v1.3.0)",
     "features": ["streaming simulation", "fraud rings",
                  "risk journey", "model registry"]},
    {"level": "Upgrade 1 (v1.4.0)",
     "features": ["backpressure + dead-letter",
                  "ring visualization", "model A/B test",
                  "alert correlation"]},
    {"level": "Upgrade Level 2 (v1.5.0)",
     "features": ["exactly-once stream", "ring case linking",
                  "SHAP-like explainability", "SLA escalation"]},
    {"level": "Upgrade Level 3 (v1.6.0)",
     "features": ["schema registry", "ring evolution",
                  "fairness audit", "shift handover"]},
    {"level": "Upgrade Level 4 (v1.7.0)",
     "features": ["stream windowing", "ring risk forecast",
                  "model monitoring", "incident timeline"]},
    {"level": "Level 5 Final (v1.8.0)",
     "features": ["unified control center", "health score",
                  "final all-level simulation",
                  "executive Phase 5 report"]},
]

HONEST_SCOPE = ("Synthetic-data defensive prototype. The Phase 5 "
                "control center aggregates this prototype's own "
                "synthetic simulations; the health score is an "
                "analyst-attention indicator, not a safety "
                "certification or proof of fraud. No real bank, "
                "customer, streaming platform or ML serving system "
                "is touched. Not production banking software.")

# Transparent weights: stream plumbing, graph risk, model health and
# SOC operations each contribute a labelled share of the score.
HEALTH_WEIGHTS = {"stream": 0.30, "graph": 0.25,
                  "model": 0.25, "operations": 0.20}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _checksum(payload) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 1)


def _grade(score: float) -> str:
    return ("A" if score >= 90 else "B" if score >= 80 else
            "C" if score >= 65 else "D" if score >= 50 else "E")


def _status(score: float) -> str:
    return ("healthy" if score >= 85 else "watch" if score >= 70 else
            "degraded" if score >= 50 else "critical")


# --------------------------------------------------------------------------
# 1. Stream + graph + model (+ operations) health score
# --------------------------------------------------------------------------
def health_score(stream: dict, graph: dict, model: dict,
                 operations: dict) -> dict:
    """Transparent weighted health score from component summaries.

    Each component starts at 100 and loses labelled points for
    concrete signals (consumer lag, backpressure, dead letters,
    high-risk/growing rings, degraded models, fairness review,
    SLA breaches). Every deduction is returned with its reason so
    the score is explainable, never a black box.
    """
    deductions: list[dict] = []

    def deduct(component: str, points: float, reason: str) -> float:
        points = round(float(points), 1)
        if points > 0:
            deductions.append({"component": component,
                               "points": points, "reason": reason})
        return points

    # --- stream (broker lag, backpressure, DLQ, exactly-once,
    #     schema registry, window buffer) ---
    s = 100.0
    lag = stream.get("consumer_lag", 0) or 0
    s -= deduct("stream", min(20, lag / 10),
                f"consumer lag {lag} records")
    pressure = stream.get("pressure_level", "normal")
    s -= deduct("stream",
                {"critical": 25, "elevated": 12}.get(pressure, 0),
                f"backpressure pressure is {pressure}")
    dlq = stream.get("dead_letter_count", 0) or 0
    s -= deduct("stream", min(15, dlq * 3),
                f"{dlq} dead-letter record(s) awaiting replay")
    if stream.get("exactly_once_holds") is False:
        s -= deduct("stream", 30,
                    "exactly-once invariant does not hold")
    if not stream.get("schema_subjects"):
        s -= deduct("stream", 5, "no schema subjects registered")
    rejected = stream.get("window_rejected_capacity", 0) or 0
    s -= deduct("stream", min(10, rejected / 20),
                f"{rejected} window event(s) rejected at capacity")

    # --- graph (ring count / risk / growth) ---
    g = 100.0
    max_risk = graph.get("max_ring_risk", 0) or 0
    g -= deduct("graph", max(0, (max_risk - 50) * 0.6),
                f"highest fraud-ring risk score {max_risk}")
    growing = graph.get("growing_rings", 0) or 0
    g -= deduct("graph", min(20, growing * 8),
                f"{growing} ring(s) forecast growing")
    priority = graph.get("priority_review_rings", 0) or 0
    g -= deduct("graph", min(15, priority * 7),
                f"{priority} ring(s) need priority review")

    # --- model (monitoring health, alerts, fairness verdict) ---
    m = 100.0
    degraded = model.get("degraded_models", 0) or 0
    watch = model.get("watch_models", 0) or 0
    m -= deduct("model", min(40, degraded * 20),
                f"{degraded} model(s) degraded in monitoring")
    m -= deduct("model", min(15, watch * 6),
                f"{watch} model(s) on monitoring watch")
    if model.get("fairness_verdict") == "review":
        m -= deduct("model", 10,
                    "fairness audit verdict is review (synthetic "
                    "cohorts; not certification)")

    # --- operations (queue, SLA, correlation, audit chain) ---
    o = 100.0
    breached = operations.get("sla_breached", 0) or 0
    o -= deduct("operations", min(30, breached * 6),
                f"{breached} SLA-breached open alert(s)")
    unassigned_p1 = operations.get("unassigned_p1", 0) or 0
    o -= deduct("operations", min(20, unassigned_p1 * 8),
                f"{unassigned_p1} unassigned P1 alert(s)")
    clusters = operations.get("correlation_clusters", 0) or 0
    o -= deduct("operations", min(12, clusters * 3),
                f"{clusters} correlated alert cluster(s) to triage")
    if operations.get("audit_chain_valid") is False:
        o -= deduct("operations", 35, "audit hash chain invalid")

    components = {"stream": _clamp(s), "graph": _clamp(g),
                  "model": _clamp(m), "operations": _clamp(o)}
    overall = _clamp(sum(components[k] * HEALTH_WEIGHTS[k]
                         for k in HEALTH_WEIGHTS))
    actions = []
    for d in sorted(deductions, key=lambda x: -x["points"]):
        actions.append(f"[{d['component']}] review: {d['reason']} "
                       f"(-{d['points']} pts)")
    if not actions:
        actions.append("No deductions: keep monitoring; run the "
                       "final Phase 5 simulation once this shift.")
    result = {
        "score": overall, "grade": _grade(overall),
        "status": _status(overall),
        "components": components, "weights": dict(HEALTH_WEIGHTS),
        "deductions": deductions,
        "recommended_actions": actions[:8],
        "method": ("transparent weighted score: stream 30%, graph "
                   "25%, model 25%, operations 20%; labelled point "
                   "deductions per signal"),
        "simulation": True, "data": "synthetic only",
        "note": ("analyst-attention indicator over synthetic "
                 "prototype state; not a safety certification, "
                 "not proof of fraud, no auto-action is taken"),
    }
    result["checksum"] = _checksum(result)
    return result


# --------------------------------------------------------------------------
# 2. Unified Phase 5 control center
# --------------------------------------------------------------------------
def control_center(store, graph, registry, broker, backpressure,
                   exactly_once, schema_registry, window_stream,
                   tenant_id: str = "default-bank") -> dict:
    """One API view over every Phase 5 level for a tenant.

    Aggregates live prototype state: stream plumbing (broker,
    backpressure/DLQ, exactly-once, schema registry, windows),
    graph risk (rings, evolution, forecast), model health
    (registry, monitoring, fairness) and SOC operations (queue,
    SLA plan, correlation, audit chain) — plus the health score.
    Read-only: nothing is simulated, mutated or auto-acted here.
    """
    broker_status = broker.status()
    consumer_lag = sum(g.get("lag", 0)
                       for g in broker_status["consumer_groups"])
    bp_status = backpressure.status()
    eo_status = exactly_once.status()
    subjects = schema_registry.list_subjects()
    window_status = window_stream.status()

    rings = fraud_rings(graph, min_size=3)
    evolution = fraud_ring_evolution(graph, windows=4, min_size=3)
    forecast = fraud_ring_forecast(graph, windows=4, horizon=2,
                                   min_size=3)
    max_ring_risk = max((r["risk_score"] for r in rings["rings"]),
                        default=0)
    growing = sum(1 for f in forecast["forecasts"]
                  if f["trend"] == "growing")
    priority = sum(1 for f in forecast["forecasts"]
                   if f["recommended_attention"] == "priority review")

    monitoring = model_monitoring(registry, store,
                                  tenant_id=tenant_id)
    fairness = fairness_audit("isolation-forest")
    degraded = sum(1 for mod in monitoring["models"]
                   if mod["health"] == "degraded")
    watch = sum(1 for mod in monitoring["models"]
                if mod["health"] == "watch")

    alerts = store.alerts(tenant_id=tenant_id, limit=500)
    queue = store.queue_summary(tenant_id)
    sla = sla_escalation_plan(alerts)
    correlation = correlate_alerts(alerts)
    audit = store.verify_audit_chain()
    timeline = incident_timeline(store, tenant_id, limit=50)

    health = health_score(
        stream={"consumer_lag": consumer_lag,
                "pressure_level": bp_status["pressure_level"],
                "dead_letter_count": bp_status["dead_letter_count"],
                "exactly_once_holds":
                    eo_status["exactly_once_holds"],
                "schema_subjects": subjects["subject_count"],
                "window_rejected_capacity":
                    window_status["rejected_capacity_total"]},
        graph={"max_ring_risk": max_ring_risk,
               "growing_rings": growing,
               "priority_review_rings": priority},
        model={"degraded_models": degraded, "watch_models": watch,
               "fairness_verdict": fairness["verdict"]},
        operations={"sla_breached": sla["breached"],
                    "unassigned_p1": sla["unassigned_p1"],
                    "correlation_clusters":
                        correlation["cluster_count"],
                    "audit_chain_valid": audit.get("valid")})

    result = {
        "version": VERSION, "phase": PHASE, "release": RELEASE,
        "tenant_id": tenant_id,
        "generated_at": _now().isoformat(),
        "levels": LEVELS,
        "health": health,
        "stream": {
            "broker": broker_status, "consumer_lag": consumer_lag,
            "backpressure": bp_status,
            "exactly_once": eo_status,
            "schema_registry": subjects,
            "windows": window_status,
        },
        "graph": {
            "summary": graph.summary(),
            "rings": rings,
            "max_ring_risk": max_ring_risk,
            "evolution": {"rings_tracked":
                          evolution["rings_tracked"],
                          "events": evolution["events"][:10]},
            "forecast": {"ring_count": forecast["ring_count"],
                         "growing_rings": growing,
                         "priority_review_rings": priority,
                         "forecasts": forecast["forecasts"]},
        },
        "model": {
            "registry": registry.list(),
            "monitoring": {
                "models": [{k: mod[k] for k in (
                    "name", "champion_version", "health",
                    "health_reasons", "f1_drop", "feature_psi",
                    "psi_band")} for mod in monitoring["models"]],
                "monitoring_alerts":
                    monitoring["monitoring_alerts"],
            },
            "fairness": {"verdict": fairness["verdict"],
                         "four_fifths_ratio":
                             fairness["four_fifths_ratio"],
                         "findings": fairness["findings"],
                         "note": fairness["note"]},
        },
        "operations": {
            "queue": queue,
            "sla": {"breached": sla["breached"],
                    "near_breach": sla["near_breach"],
                    "unassigned_p1": sla["unassigned_p1"],
                    "top_actions": sla["actions"][:5]},
            "correlation": {
                "cluster_count": correlation["cluster_count"],
                "alerts_in_clusters":
                    correlation["alerts_in_clusters"],
                "top_clusters": correlation["clusters"][:5]},
            "audit_chain": audit,
            "incident_timeline": {
                "event_count": timeline.get("event_count", 0),
                "phase_counts": timeline.get("phases", {})},
        },
        "read_only": True,
        "simulation": True, "data": "synthetic only",
        "honest_scope": HONEST_SCOPE,
    }
    result["checksum"] = _checksum(
        {k: v for k, v in result.items() if k != "generated_at"})
    return result


# --------------------------------------------------------------------------
# 3. Final simulation combining all Phase 5 levels
# --------------------------------------------------------------------------
def _synthetic_ring_graph() -> MuleGraph:
    """Timestamped synthetic mule-ring graph for the final run."""
    graph = MuleGraph()
    base = datetime(2026, 12, 30, tzinfo=timezone.utc)
    members = ["MULE-A", "MULE-B", "MULE-C", "MULE-D", "MULE-E"]
    # Ring forms, then expands: edges spread over time so evolution
    # and forecast have real history to work on.
    plan = [("VICTIM-1", "MULE-A", 45000, 0),
            ("VICTIM-2", "MULE-A", 47000, 30),
            ("VICTIM-3", "MULE-B", 44000, 60),
            ("MULE-A", "MULE-B", 90000, 90),
            ("MULE-B", "MULE-C", 88000, 150),
            ("MULE-C", "MULE-D", 86000, 240),
            ("MULE-D", "MULE-E", 84000, 360),
            ("MULE-E", "MULE-A", 82000, 480),
            ("VICTIM-4", "MULE-C", 46000, 540),
            ("VICTIM-5", "MULE-D", 48000, 600)]
    for src, dst, amount, minutes in plan:
        graph.record(src, dst, amount,
                     base + timedelta(minutes=minutes),
                     device="DEV-SHARED-1", ip="198.51.100.7")
    for member in members:
        graph.device_accounts["DEV-SHARED-1"].add(member)
        graph.ip_accounts["198.51.100.7"].add(member)
    return graph


def _check(name: str, level: str, passed: bool, detail: str) -> dict:
    return {"name": name, "level": level, "passed": bool(passed),
            "detail": detail}


def final_phase5_simulation(seed: int = 42) -> dict:
    """Run every Phase 5 level in one isolated synthetic simulation.

    Fresh in-process instances are used, so the run never pollutes
    live prototype state and is safe to repeat. Each level
    contributes labelled checks; the run ends with the unified
    health score over the simulated end state.
    """
    started = time.perf_counter()
    checks: list[dict] = []
    from .store import Store  # local: avoid import cycle at module load
    store = Store(":memory:")
    graph = _synthetic_ring_graph()
    registry = ModelRegistry()
    broker = StreamBroker()
    backpressure = BackpressureStream(capacity=100, policy="reject")
    exactly_once = ExactlyOnceStream()
    schema_registry = SchemaRegistry()
    window_stream = WindowStream()

    # --- Phase 5 base: streaming, rings, registry ---
    stream = broker.simulate(30)
    checks.append(_check(
        "streaming simulation publishes + polls", "Phase 5",
        stream["published"] == 30 and stream["blocked"] == 6,
        f"published {stream['published']}, blocked "
        f"{stream['blocked']}, allowed {stream['allowed']}"))
    rings = fraud_rings(graph, min_size=3)
    checks.append(_check(
        "fraud ring detection", "Phase 5",
        rings["ring_count"] >= 1
        and rings["rings"][0]["size"] >= 5,
        f"{rings['ring_count']} ring(s), largest size "
        f"{rings['rings'][0]['size'] if rings['rings'] else 0}, "
        f"risk {rings['rings'][0]['risk_score'] if rings['rings'] else 0}"))
    drift = registry.drift("graph-risk", 0.80)
    checks.append(_check(
        "model registry + drift check", "Phase 5",
        drift is not None and drift["drift_detected"] is True,
        f"graph-risk F1 drop {drift['f1_drop'] if drift else '?'} "
        "flagged for review"))

    # --- Upgrade 1: backpressure/DLQ, visualization, A/B, correlation
    bp = backpressure.simulate(count=120, consumer_rate=40)
    replay = backpressure.replay_dead_letters(fix_poison=True)
    drained = backpressure.process(200)
    checks.append(_check(
        "backpressure + dead-letter replay", "Upgrade 1",
        bp["rejected_backpressure"] > 0
        and bp["dead_lettered_total"] > 0
        and replay["replayed"] == bp["dead_lettered_total"],
        f"burst 120: accepted {bp['accepted']}, rejected "
        f"{bp['rejected_backpressure']} (never silent), "
        f"dead-lettered {bp['dead_lettered_total']}, replayed "
        f"{replay['replayed']}, processed after replay "
        f"{drained['processed']}"))
    viz = fraud_ring_visualization(graph, min_size=3)
    checks.append(_check(
        "fraud ring visualization data", "Upgrade 1",
        len(viz["nodes"]) >= 5 and len(viz["edges"]) >= 5,
        f"{len(viz['nodes'])} nodes, {len(viz['edges'])} edges, "
        "deterministic layout"))
    ab = ab_test_simulation(registry, "isolation-forest",
                            sample_size=1000, seed=seed)
    checks.append(_check(
        "model A/B test simulation", "Upgrade 1",
        ab is not None and ab["auto_promoted"] is False,
        f"winner {ab['winner'] if ab else None}, "
        "auto_promoted false (analyst approval always required)"))
    now = _now()
    synth_alerts = [
        {"id": i + 1, "account_id": "MULE-A", "type": "VELOCITY",
         "severity": "HIGH", "status": "OPEN", "priority": "P1",
         "assignee": None,
         "sla_due": (now - timedelta(minutes=45)).isoformat(),
         "ts": now.isoformat()} for i in range(3)]
    correlation = correlate_alerts(synth_alerts)
    checks.append(_check(
        "alert correlation", "Upgrade 1",
        correlation["cluster_count"] >= 1,
        f"{correlation['cluster_count']} cluster(s), "
        f"{correlation['alerts_in_clusters']} alerts grouped"))

    # --- Level 2: exactly-once, case linking, explain, SLA ---
    eo = exactly_once.simulate(count=40)
    checks.append(_check(
        "exactly-once stream simulation", "Level 2",
        eo["exactly_once_holds"] is True
        and eo["replay_applied"] == 0,
        f"40 unique applied once, replay duplicates suppressed "
        f"{eo['replay_duplicates_suppressed']}"))
    case_plan = ring_case_link_plan(graph, synth_alerts, [],
                                    min_size=3)
    checks.append(_check(
        "fraud-ring case linking plan", "Level 2",
        case_plan["ring_count"] >= 1,
        f"{case_plan['ring_count']} ring case(s) planned (dry-run)"))
    explain = explain_features()
    checks.append(_check(
        "SHAP-like explainability", "Level 2",
        explain["additivity_holds"] is True,
        f"score {explain['score']} ({explain['decision_band']}), "
        "baseline + contributions = score"))
    sla = sla_escalation_plan(synth_alerts, now=now)
    checks.append(_check(
        "SLA escalation plan", "Level 2",
        sla["breached"] == 3 and sla["unassigned_p1"] == 3,
        f"breached {sla['breached']}, unassigned P1 "
        f"{sla['unassigned_p1']}, ladder to duty manager"))

    # --- Level 3: schema registry, evolution, fairness, handover ---
    latest_fields = dict(
        schema_registry.get("transactions-value")["fields"])
    latest_fields["iban"] = {"type": "string", "required": True}
    incompatible = schema_registry.register(
        "transactions-value", latest_fields, "BACKWARD")
    valid = schema_registry.validate_payload(
        "transactions-value",
        {"transaction_id": "TXN-1", "from_account": "A",
         "to_account": "B", "amount": 1000, "decision": "ALLOW"})
    checks.append(_check(
        "schema registry compatibility gate", "Level 3",
        incompatible["registered"] is False
        and valid["valid"] is True,
        "incompatible schema refused with reasons; valid payload "
        "accepted"))
    evolution = fraud_ring_evolution(graph, windows=4, min_size=3)
    checks.append(_check(
        "fraud-ring temporal evolution", "Level 3",
        evolution["rings_tracked"] >= 1
        and len(evolution["events"]) >= 1,
        f"{evolution['rings_tracked']} ring(s) tracked, events: "
        + ", ".join(e["event"] for e in evolution["events"][:4])))
    fairness = fairness_audit("isolation-forest", seed=seed)
    checks.append(_check(
        "model fairness audit simulation", "Level 3",
        fairness["verdict"] in ("pass", "review"),
        f"verdict {fairness['verdict']}, four-fifths "
        f"{fairness['four_fifths_ratio']} (not certification)"))
    handover = shift_handover_report(store, "default-bank")
    checks.append(_check(
        "SOC shift handover report", "Level 3",
        bool(handover["markdown"]) and bool(handover["checksum"]),
        f"queue open {handover['queue']['open']}, "
        f"{len(handover['next_actions'])} next action(s)"))

    # --- Level 4: windowing, forecast, monitoring, timeline ---
    windows = window_stream.simulate(count=120, seed=seed)
    checks.append(_check(
        "stream windowing aggregation", "Level 4",
        windows["tumbling_5m"]["window_count"] >= 1,
        f"120 events -> {windows['tumbling_5m']['window_count']} "
        "tumbling windows, late events counted"))
    forecast = fraud_ring_forecast(graph, windows=4, horizon=2,
                                   min_size=3)
    checks.append(_check(
        "fraud-ring risk forecast", "Level 4",
        forecast["ring_count"] >= 1,
        f"{forecast['ring_count']} forecast(s), trend "
        f"{forecast['forecasts'][0]['trend'] if forecast['forecasts'] else 'n/a'} "
        "(planning aid, not prediction)"))
    monitoring = model_monitoring(registry, store, seed=seed)
    checks.append(_check(
        "model monitoring dashboard data", "Level 4",
        monitoring["model_count"] >= 2,
        f"{monitoring['model_count']} models, "
        f"{len(monitoring['monitoring_alerts'])} monitoring "
        "alert(s), no auto-retrain"))
    timeline = incident_timeline(store, "default-bank")
    checks.append(_check(
        "incident timeline reconstruction", "Level 4",
        "event_count" in timeline and bool(timeline["checksum"]),
        f"{timeline['event_count']} event(s) reconstructed "
        "(tenant-scoped)"))

    # --- Level 5: control center + health over simulated end state
    center = control_center(store, graph, registry, broker,
                            backpressure, exactly_once,
                            schema_registry, window_stream)
    health = center["health"]
    checks.append(_check(
        "unified control center + health score", "Level 5 Final",
        center["read_only"] is True
        and 0 <= health["score"] <= 100
        and set(health["components"]) == set(HEALTH_WEIGHTS),
        f"health {health['score']}/100 grade {health['grade']} "
        f"({health['status']}), components "
        f"{health['components']}"))

    passed = sum(1 for c in checks if c["passed"])
    result = {
        "simulation": "BankShield Phase 5 final all-level simulation",
        "version": VERSION, "phase": PHASE, "release": RELEASE,
        "seed": seed,
        "checks": checks, "passed": passed, "total": len(checks),
        "all_passed": passed == len(checks),
        "levels_covered": [lvl["level"] for lvl in LEVELS],
        "health": health,
        "isolated": True,
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        "data": "synthetic only", "honest_scope": HONEST_SCOPE,
        "note": ("fresh in-process instances; live prototype state "
                 "is never polluted by this run"),
    }
    result["checksum"] = _checksum(
        {k: v for k, v in result.items() if k != "duration_ms"})
    return result


# --------------------------------------------------------------------------
# 4. Executive Phase 5 report (JSON + Markdown)
# --------------------------------------------------------------------------
def executive_phase5_report(store, graph, registry, broker,
                            backpressure, exactly_once,
                            schema_registry, window_stream,
                            tenant_id: str = "default-bank",
                            run_simulation: bool = True) -> dict:
    """Executive Phase 5 report: health, levels, final simulation,
    operations snapshot and honest scope — JSON + Markdown."""
    center = control_center(store, graph, registry, broker,
                            backpressure, exactly_once,
                            schema_registry, window_stream,
                            tenant_id=tenant_id)
    simulation = (final_phase5_simulation()
                  if run_simulation else None)
    health = center["health"]
    report = {
        "version": VERSION, "phase": PHASE, "release": RELEASE,
        "tenant_id": tenant_id,
        "generated_at": _now().isoformat(),
        "headline": ("BankShield AI Phase 5 Level 5 Final Advance "
                     "Upgrade — unified streaming, graph and model "
                     "defence control center (synthetic-data "
                     "prototype)"),
        "health": health,
        "levels": LEVELS,
        "final_simulation": (
            {"passed": simulation["passed"],
             "total": simulation["total"],
             "all_passed": simulation["all_passed"],
             "checks": simulation["checks"],
             "health_score": simulation["health"]["score"]}
            if simulation else None),
        "operations": {
            "queue": center["operations"]["queue"],
            "sla": {k: center["operations"]["sla"][k] for k in
                    ("breached", "near_breach", "unassigned_p1")},
            "correlation_clusters":
                center["operations"]["correlation"]["cluster_count"],
            "audit_chain_valid":
                center["operations"]["audit_chain"].get("valid"),
        },
        "graph": {"rings": center["graph"]["rings"]["ring_count"],
                  "max_ring_risk": center["graph"]["max_ring_risk"],
                  "growing_rings":
                      center["graph"]["forecast"]["growing_rings"]},
        "model": {
            "monitoring_alerts": len(
                center["model"]["monitoring"]["monitoring_alerts"]),
            "fairness_verdict":
                center["model"]["fairness"]["verdict"]},
        "stream": {
            "consumer_lag": center["stream"]["consumer_lag"],
            "pressure_level":
                center["stream"]["backpressure"]["pressure_level"],
            "dead_letter_count":
                center["stream"]["backpressure"]["dead_letter_count"],
            "exactly_once_holds":
                center["stream"]["exactly_once"]
                ["exactly_once_holds"],
            "schema_subjects":
                center["stream"]["schema_registry"]["subject_count"],
        },
        "recommended_actions": health["recommended_actions"],
        "data": "synthetic only", "honest_scope": HONEST_SCOPE,
        "note": ("executive summary of synthetic prototype state; "
                 "health score is an analyst-attention indicator, "
                 "not certification or proof of fraud"),
    }
    report["markdown"] = _executive_markdown(report)
    report["checksum"] = _checksum(
        {k: v for k, v in report.items()
         if k not in ("markdown", "generated_at")})
    return report


def _executive_markdown(report: dict) -> str:
    h = report["health"]
    sim = report["final_simulation"]
    lines = [
        "# BankShield AI — Executive Phase 5 Report (v2.0.0)",
        "",
        f"- Release: {report['release']}",
        f"- Tenant: {report['tenant_id']} · Generated: "
        f"{report['generated_at']}",
        "- Data: synthetic only (defensive prototype, not "
        "production banking software)",
        "",
        "## Health score",
        f"- **{h['score']}/100 · grade {h['grade']} · "
        f"{h['status']}**",
        f"- Components: stream {h['components']['stream']}, "
        f"graph {h['components']['graph']}, model "
        f"{h['components']['model']}, operations "
        f"{h['components']['operations']}",
        "- Indicator for analyst attention only — not a safety "
        "certification.",
        "",
        "## Phase 5 levels",
    ]
    lines += [f"- **{lvl['level']}**: {', '.join(lvl['features'])}"
              for lvl in report["levels"]]
    lines += ["", "## Final all-level simulation"]
    if sim:
        lines.append(f"- Checks passed: **{sim['passed']} / "
                     f"{sim['total']}**"
                     + (" (all passed)" if sim["all_passed"] else ""))
        lines += [f"- {'PASS' if c['passed'] else 'FAIL'} "
                  f"[{c['level']}] {c['name']} — {c['detail']}"
                  for c in sim["checks"]]
    else:
        lines.append("- Not run for this report.")
    q = report["operations"]["queue"]
    lines += [
        "",
        "## Operations snapshot",
        f"- Open alerts: {q['open']} (P1: {q['p1_open']}, "
        f"SLA breached: {report['operations']['sla']['breached']})",
        f"- Fraud rings: {report['graph']['rings']} "
        f"(max risk {report['graph']['max_ring_risk']}, growing "
        f"{report['graph']['growing_rings']})",
        f"- Model monitoring alerts: "
        f"{report['model']['monitoring_alerts']} · fairness "
        f"verdict: {report['model']['fairness_verdict']}",
        f"- Stream: lag {report['stream']['consumer_lag']}, "
        f"pressure {report['stream']['pressure_level']}, "
        f"dead letters {report['stream']['dead_letter_count']}, "
        f"exactly-once holds: "
        f"{report['stream']['exactly_once_holds']}",
        "",
        "## Recommended actions (human decision required)",
    ]
    lines += [f"{i}. {a}" for i, a in
              enumerate(report["recommended_actions"], 1)]
    lines += ["", f"_{report['honest_scope']}_"]
    return "\n".join(lines) + "\n"
