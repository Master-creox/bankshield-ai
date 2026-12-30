"""Phase 5 Upgrade Level 2 (v1.5.0): stream exactly-once simulation,
fraud-ring case linking, SHAP-like explainability simulation, and analyst
SLA escalation engine.

Synthetic/defensive prototype only. No real Kafka, bank system, customer,
or ML training data is used. "Exactly-once" and "SHAP-like" here are
transparent in-process simulations of the real concepts (idempotent
producer + consumer dedupe ledger; additive feature contributions), not
claims about a production streaming platform or a trained model.
Ring/case links and SLA escalations are analyst review aids, never
proof of fraud.
"""
from __future__ import annotations

import hashlib
import json
import threading
from collections import deque
from datetime import datetime, timedelta, timezone

from .phase5 import fraud_rings

VERSION = "1.5.0"
PHASE = "phase-5-upgrade-level-2"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_ts(value) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


# --------------------------------------------------------------------------
# 1. Exactly-once stream simulation
# --------------------------------------------------------------------------
class ExactlyOnceStream:
    """Idempotent producer + consumer dedupe ledger simulation.

    Real exactly-once streaming (e.g. Kafka transactions) combines:
    - an idempotent producer: each record carries (producer_id, sequence)
      and the broker drops retries of a sequence it already stored;
    - a consumer that records processed record IDs in a dedupe ledger
      *with* the effect, so a crash/replay re-delivery is recognised
      and skipped instead of applied twice.

    This class simulates both halves in-process. Duplicates are always
    counted and reported, never silently swallowed.
    """

    def __init__(self, retention: int = 1000):
        self.retention = max(10, int(retention))
        self.log: deque = deque(maxlen=self.retention)
        self._seen_producer_seq: set[tuple[str, int]] = set()
        self._applied_ids: set[str] = set()
        self.applied: list[dict] = []
        self.lock = threading.Lock()
        self.metrics = {"publish_attempts": 0, "stored": 0,
                        "producer_duplicates_suppressed": 0,
                        "deliveries": 0, "applied_once": 0,
                        "consumer_duplicates_suppressed": 0,
                        "replays": 0}

    def publish(self, producer_id: str, sequence: int, key: str,
                payload: dict) -> dict:
        """Idempotent publish: same (producer_id, sequence) stored once."""
        sequence = int(sequence)
        if sequence < 0:
            raise ValueError("sequence must be >= 0")
        with self.lock:
            self.metrics["publish_attempts"] += 1
            identity = (str(producer_id), sequence)
            if identity in self._seen_producer_seq:
                self.metrics["producer_duplicates_suppressed"] += 1
                return {"stored": False, "duplicate": True,
                        "producer_id": identity[0], "sequence": sequence,
                        "reason": "idempotent producer: sequence already "
                                  "stored, retry suppressed",
                        "simulation": True, "data": "synthetic only"}
            self._seen_producer_seq.add(identity)
            record = {"record_id": f"{identity[0]}:{sequence}",
                      "producer_id": identity[0], "sequence": sequence,
                      "key": str(key), "payload": payload or {},
                      "stored_at": _now().isoformat(),
                      "data": "synthetic only"}
            self.log.append(record)
            self.metrics["stored"] += 1
            return {"stored": True, "duplicate": False,
                    "record_id": record["record_id"],
                    "log_size": len(self.log),
                    "simulation": True, "data": "synthetic only"}

    def process(self, max_records: int = 100,
                redeliver: bool = False) -> dict:
        """Consumer tick: apply each stored record at most once.

        ``redeliver=True`` simulates a crash/replay where the consumer
        re-reads from the start; the dedupe ledger suppresses every
        already-applied record.
        """
        applied_now, suppressed = [], 0
        with self.lock:
            if redeliver:
                self.metrics["replays"] += 1
            for record in list(self.log)[:max(0, int(max_records))]:
                self.metrics["deliveries"] += 1
                if record["record_id"] in self._applied_ids:
                    suppressed += 1
                    self.metrics["consumer_duplicates_suppressed"] += 1
                    continue
                self._applied_ids.add(record["record_id"])
                self.applied.append(record)
                applied_now.append(record["record_id"])
                self.metrics["applied_once"] += 1
        return {"applied_now": applied_now,
                "applied_count": len(applied_now),
                "duplicates_suppressed": suppressed,
                "total_applied": len(self.applied),
                "exactly_once_holds": (
                    len(self._applied_ids) == len(self.applied)),
                "simulation": True, "data": "synthetic only"}

    def simulate(self, count: int = 40, duplicate_every: int = 4) -> dict:
        """Publish with producer retries, process, crash-replay, verify."""
        count = max(1, min(int(count), 500))
        duplicate_every = max(2, int(duplicate_every))
        retries = 0
        for i in range(count):
            payload = {"transaction_id": f"EO-{i + 1}",
                       "amount": 90000 if i % 5 == 0 else 1000 + i,
                       "decision": "BLOCK" if i % 5 == 0 else "ALLOW"}
            self.publish("bankshield-producer", i, f"ACC-{1000 + i % 8}",
                         payload)
            if i % duplicate_every == 0:
                # Producer timeout -> retry same sequence (must dedupe).
                retries += 1
                self.publish("bankshield-producer", i,
                             f"ACC-{1000 + i % 8}", payload)
        first = self.process(max_records=count + retries)
        replay = self.process(max_records=count + retries, redeliver=True)
        blocked = sum(1 for r in self.applied
                      if r["payload"].get("decision") == "BLOCK")
        return {"published_unique": count, "producer_retries": retries,
                "first_pass_applied": first["applied_count"],
                "replay_applied": replay["applied_count"],
                "replay_duplicates_suppressed":
                    replay["duplicates_suppressed"],
                "total_applied": len(self.applied),
                "blocked_applied_once": blocked,
                "exactly_once_holds": (
                    len(self.applied) == count
                    and replay["applied_count"] == 0),
                "metrics": dict(self.metrics),
                "simulation": True, "data": "synthetic only",
                "note": "in-process simulation of idempotent producer + "
                        "consumer dedupe ledger; no real Kafka"}

    def status(self) -> dict:
        with self.lock:
            return {"simulation": True,
                    "mode": "exactly-once (simulated)",
                    "log_size": len(self.log),
                    "applied_records": len(self.applied),
                    "metrics": dict(self.metrics),
                    "exactly_once_holds": (
                        len(self._applied_ids) == len(self.applied)),
                    "data": "synthetic only",
                    "note": "idempotent producer + dedupe ledger "
                            "simulation; no real streaming platform"}


# --------------------------------------------------------------------------
# 2. Fraud-ring case linking
# --------------------------------------------------------------------------
def ring_case_link_plan(graph, alerts: list[dict], cases: list[dict],
                        min_size: int = 3) -> dict:
    """Plan linking each fraud ring to one SOC case (dry-run, no writes).

    A ring maps to a case titled ``Fraud ring RING-n (<members>)``;
    matching alerts are open alerts whose account is a ring member.
    Existing cases with the same ring title are reported as already
    linked so applying the plan is idempotent.
    """
    rings = fraud_rings(graph, min_size)["rings"]
    existing_titles = {c.get("title"): c for c in cases}
    plan = []
    for ring in rings:
        members = set(ring["members"])
        title = (f"Fraud ring {ring['ring_id']} "
                 f"({', '.join(ring['members'][:4])}"
                 f"{'…' if len(ring['members']) > 4 else ''})")
        matching = [a for a in alerts
                    if a.get("account_id") in members
                    and a.get("status") == "OPEN"]
        existing = existing_titles.get(title)
        plan.append({
            "ring_id": ring["ring_id"], "members": ring["members"],
            "size": ring["size"], "risk_score": ring["risk_score"],
            "case_title": title,
            "matching_open_alert_ids": [a["id"] for a in matching],
            "matching_alert_count": len(matching),
            "already_linked_case_id": existing["id"] if existing else None,
            "action": ("already_linked" if existing else "create_case"),
        })
    return {"plan": plan, "ring_count": len(plan),
            "cases_to_create": sum(1 for p in plan
                                   if p["action"] == "create_case"),
            "dry_run": True, "data": "synthetic only",
            "note": "review signal, not proof; applying creates/links "
                    "cases for analyst investigation only"}


def apply_ring_case_links(store, graph, tenant_id: str,
                          actor: str = "analyst",
                          min_size: int = 3) -> dict:
    """Apply the plan via the store's case APIs (idempotent)."""
    alerts = store.alerts(tenant_id=tenant_id, limit=500)
    cases = store.cases(tenant_id=tenant_id)
    plan = ring_case_link_plan(graph, alerts, cases, min_size)
    created, skipped = [], []
    for item in plan["plan"]:
        if item["action"] == "already_linked":
            skipped.append({"ring_id": item["ring_id"],
                            "case_id": item["already_linked_case_id"],
                            "reason": "case already exists for this ring"})
            continue
        case = store.create_case(
            title=item["case_title"],
            account_id=item["members"][0] if item["members"] else None,
            priority="P1" if item["risk_score"] >= 85 else "P2",
            summary=(f"Auto-linked from fraud-ring detection "
                     f"({item['size']} synthetic accounts, ring risk "
                     f"{item['risk_score']}). Review signal, not proof."),
            alert_ids=item["matching_open_alert_ids"],
            actor=actor, tenant_id=tenant_id)
        created.append({"ring_id": item["ring_id"],
                        "case_id": case["id"],
                        "linked_alerts": case.get("linked_alerts", 0),
                        "priority": case.get("priority")})
    return {"created": created, "skipped": skipped,
            "created_count": len(created), "skipped_count": len(skipped),
            "tenant_id": tenant_id, "dry_run": False,
            "data": "synthetic only",
            "note": "idempotent: re-running creates no duplicate cases"}


# --------------------------------------------------------------------------
# 3. SHAP-like feature-contribution explainability simulation
# --------------------------------------------------------------------------
# Transparent simulation weights: contribution = weight * normalised value.
# This mimics SHAP's additivity (baseline + sum(contributions) = score)
# without pretending a real SHAP explainer or trained model exists.
FEATURE_WEIGHTS = {
    "amount_vs_profile": 28.0,
    "velocity_1h": 22.0,
    "new_beneficiary": 16.0,
    "device_change": 14.0,
    "geo_distance": 12.0,
    "channel_risk": 8.0,
    "account_age_trust": -12.0,
    "trusted_payee_history": -14.0,
}
DEFAULT_FEATURES = {"amount_vs_profile": 0.9, "velocity_1h": 0.8,
                    "new_beneficiary": 1.0, "device_change": 0.0,
                    "geo_distance": 0.4, "channel_risk": 0.6,
                    "account_age_trust": 0.7,
                    "trusted_payee_history": 0.0}
BASELINE_SCORE = 18.0


def explain_features(features: dict | None = None,
                     model_name: str = "isolation-forest") -> dict:
    """Additive feature contributions (SHAP-like simulation).

    Every feature value must be normalised 0..1. Unknown features are
    rejected so explanations never invent signals. The returned
    contributions sum exactly to ``score - baseline`` (additivity),
    which is the property real SHAP values guarantee.
    """
    values = dict(DEFAULT_FEATURES)
    if features:
        unknown = sorted(set(features) - set(FEATURE_WEIGHTS))
        if unknown:
            raise ValueError(f"unknown features: {', '.join(unknown)}")
        for name, value in features.items():
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"feature {name} must be numeric 0..1")
            if not 0 <= float(value) <= 1:
                raise ValueError(f"feature {name} must be 0..1")
            values[name] = float(value)
    contributions = []
    for name, weight in FEATURE_WEIGHTS.items():
        contribution = round(weight * values[name], 2)
        contributions.append({
            "feature": name, "value": values[name], "weight": weight,
            "contribution": contribution,
            "direction": ("increases_risk" if contribution > 0 else
                          "decreases_risk" if contribution < 0 else
                          "neutral"),
        })
    contributions.sort(key=lambda c: abs(c["contribution"]), reverse=True)
    total = round(sum(c["contribution"] for c in contributions), 2)
    score = round(BASELINE_SCORE + total, 2)
    clamped = max(0.0, min(100.0, score))
    top = [c for c in contributions if c["contribution"] > 0][:3]
    explanation = ("Top risk drivers: " + ", ".join(
        f"{c['feature']} (+{c['contribution']})" for c in top)
        if top else "No feature increased the risk score.")
    return {"model": model_name, "baseline_score": BASELINE_SCORE,
            "score": clamped, "unclamped_score": score,
            "contributions": contributions,
            "contribution_sum": total,
            "additivity_holds": abs(
                (BASELINE_SCORE + total) - score) < 0.01,
            "decision_band": ("BLOCK" if clamped >= 85 else
                              "HOLD" if clamped >= 65 else
                              "STEP_UP" if clamped >= 40 else "ALLOW"),
            "explanation": explanation,
            "method": "SHAP-like additive feature contributions "
                      "(simulation weights)",
            "simulation": True, "data": "synthetic only",
            "note": "not a real SHAP explainer or trained model; "
                    "weights are transparent simulation constants"}


# --------------------------------------------------------------------------
# 4. Analyst SLA escalation engine
# --------------------------------------------------------------------------
ESCALATION_LADDER = [
    {"level": 1, "role": "analyst", "after_overdue_minutes": 0},
    {"level": 2, "role": "soc_lead", "after_overdue_minutes": 30},
    {"level": 3, "role": "duty_manager", "after_overdue_minutes": 120},
]
NEAR_BREACH_MINUTES = 15
MAX_AUTO_ESCALATIONS = 3


def _escalation_level(overdue_minutes: float, priority: str) -> dict:
    level = ESCALATION_LADDER[0]
    for rung in ESCALATION_LADDER:
        if overdue_minutes >= rung["after_overdue_minutes"]:
            level = rung
    if priority == "P1" and overdue_minutes >= 30:
        # P1 jumps straight to duty manager once well overdue.
        level = ESCALATION_LADDER[2]
    return level


def sla_escalation_plan(alerts: list[dict],
                        now: datetime | None = None) -> dict:
    """Dry-run SLA escalation plan over open alerts (no writes).

    Breached alerts escalate up the ladder by overdue time (P1 faster);
    alerts due within NEAR_BREACH_MINUTES get a warning nudge;
    unassigned P1 alerts are flagged for assignment. Alerts already
    auto-escalated MAX_AUTO_ESCALATIONS times are reported, not looped.
    """
    now = now or _now()
    actions = []
    for alert in alerts:
        if alert.get("status") != "OPEN":
            continue
        due = _parse_ts(alert.get("sla_due"))
        if due is None:
            continue
        minutes_to_due = (due - now).total_seconds() / 60.0
        priority = alert.get("priority") or "P2"
        escalations = int(alert.get("escalations") or 0)
        if minutes_to_due < 0:
            overdue = round(-minutes_to_due, 1)
            rung = _escalation_level(overdue, priority)
            capped = escalations >= MAX_AUTO_ESCALATIONS
            actions.append({
                "alert_id": alert["id"], "account_id":
                    alert.get("account_id"), "priority": priority,
                "state": "breached", "overdue_minutes": overdue,
                "escalation_level": rung["level"],
                "escalate_to": rung["role"],
                "action": ("report_only_max_escalations" if capped
                           else "escalate"),
                "assignee": alert.get("assignee"),
                "escalations_so_far": escalations,
            })
        elif minutes_to_due <= NEAR_BREACH_MINUTES:
            actions.append({
                "alert_id": alert["id"], "account_id":
                    alert.get("account_id"), "priority": priority,
                "state": "near_breach",
                "minutes_to_due": round(minutes_to_due, 1),
                "escalation_level": 1, "escalate_to": "analyst",
                "action": "nudge_assignee",
                "assignee": alert.get("assignee"),
                "escalations_so_far": escalations,
            })
        if priority == "P1" and not alert.get("assignee"):
            actions.append({
                "alert_id": alert["id"], "account_id":
                    alert.get("account_id"), "priority": priority,
                "state": "unassigned_p1",
                "minutes_to_due": round(minutes_to_due, 1),
                "escalation_level": 2, "escalate_to": "soc_lead",
                "action": "assign_immediately",
                "assignee": None,
                "escalations_so_far": escalations,
            })
    actions.sort(key=lambda a: (-a["escalation_level"],
                                a.get("minutes_to_due", -9999)))
    return {"actions": actions, "action_count": len(actions),
            "breached": sum(1 for a in actions
                            if a["state"] == "breached"),
            "near_breach": sum(1 for a in actions
                               if a["state"] == "near_breach"),
            "unassigned_p1": sum(1 for a in actions
                                 if a["state"] == "unassigned_p1"),
            "ladder": ESCALATION_LADDER,
            "near_breach_window_minutes": NEAR_BREACH_MINUTES,
            "max_auto_escalations": MAX_AUTO_ESCALATIONS,
            "dry_run": True, "data": "synthetic only",
            "note": "plan only; run endpoint applies escalations "
                    "through the audited alert workflow"}


def run_sla_escalations(store, tenant_id: str, actor: str = "system",
                        now: datetime | None = None) -> dict:
    """Apply breached-alert escalations via store.alert_action (audited).

    Near-breach nudges and unassigned-P1 flags are reported, not
    auto-applied — assignment stays a human SOC decision.
    """
    alerts = store.alerts(tenant_id=tenant_id, limit=500)
    plan = sla_escalation_plan(alerts, now=now)
    applied, failed = [], []
    seen: set[int] = set()
    for action in plan["actions"]:
        if action["action"] != "escalate":
            continue
        if action["alert_id"] in seen:
            continue
        seen.add(action["alert_id"])
        try:
            updated = store.alert_action(action["alert_id"], "escalate",
                                         actor=actor,
                                         tenant_id=tenant_id)
            applied.append({"alert_id": action["alert_id"],
                            "escalate_to": action["escalate_to"],
                            "escalation_level":
                                action["escalation_level"],
                            "overdue_minutes":
                                action["overdue_minutes"],
                            "new_priority": updated.get("priority"),
                            "escalations": updated.get("escalations")})
        except (ValueError, AttributeError) as exc:
            failed.append({"alert_id": action["alert_id"],
                           "error": str(exc)})
    return {"applied": applied, "applied_count": len(applied),
            "failed": failed, "plan_summary": {
                "breached": plan["breached"],
                "near_breach": plan["near_breach"],
                "unassigned_p1": plan["unassigned_p1"]},
            "tenant_id": tenant_id, "dry_run": False,
            "data": "synthetic only",
            "note": "escalations applied through audited alert "
                    "workflow; nudges/assignment remain human actions"}


def level2_checksum(payload: dict) -> str:
    """Stable checksum helper for simulation reports."""
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                     default=str).encode()).hexdigest()
