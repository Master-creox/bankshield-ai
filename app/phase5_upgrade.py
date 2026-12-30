"""Phase 5 Upgrade 1 (v1.4.0, carried into v2.0.0): stream backpressure + dead-letter simulation,
fraud-ring visualization data, model A/B test simulation, alert correlation.

Synthetic/defensive prototype only. No real Kafka, bank system, customer,
or ML training data is used; every number here is a simulation signal for
analyst review, never proof of fraud.
"""
from __future__ import annotations

import hashlib
import math
import random
import threading
from collections import defaultdict, deque
from datetime import datetime, timezone

from .phase5 import fraud_rings

VERSION = "1.4.0"
PHASE = "phase-5-upgrade-1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_ts(value) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


class BackpressureStream:
    """Bounded in-process queue with backpressure + dead-letter simulation.

    Producer faster than consumer -> queue fills -> pressure rises ->
    policy applies: ``reject`` (producer told to slow down / retry later)
    or ``drop_oldest`` (oldest queued record dropped, counted honestly).
    Poison records (payload flagged ``poison`` or missing ``amount``)
    fail processing, retry up to ``max_attempts``, then land in the
    dead-letter queue where an analyst can inspect and replay them.
    """

    POLICIES = ("reject", "drop_oldest")

    def __init__(self, capacity: int = 100, policy: str = "reject",
                 max_attempts: int = 3):
        if policy not in self.POLICIES:
            raise ValueError(f"policy must be one of {self.POLICIES}")
        self.capacity = max(1, int(capacity))
        self.policy = policy
        self.max_attempts = max(1, int(max_attempts))
        self.queue: deque = deque()
        self.dead_letter: list[dict] = []
        self.lock = threading.Lock()
        self.metrics = {"published": 0, "accepted": 0,
                        "rejected_backpressure": 0, "dropped_oldest": 0,
                        "processed": 0, "failed_attempts": 0,
                        "dead_lettered": 0, "replayed": 0}
        self._seq = 0

    # ---------------------------------------------------------- pressure
    def pressure(self) -> dict:
        depth = len(self.queue)
        utilization = round(depth / self.capacity, 4) if self.capacity else 0
        level = ("critical" if utilization >= 0.9 else
                 "elevated" if utilization >= 0.6 else "normal")
        return {"queue_depth": depth, "capacity": self.capacity,
                "utilization": utilization, "pressure_level": level,
                "policy": self.policy,
                "advice": ("producer must slow down / shed load"
                           if level == "critical" else
                           "watch consumer lag" if level == "elevated"
                           else "healthy headroom")}

    def publish(self, key: str, payload: dict) -> dict:
        with self.lock:
            self._seq += 1
            self.metrics["published"] += 1
            record = {"id": f"BP-{self._seq}", "key": str(key),
                      "payload": payload or {}, "attempts": 0,
                      "enqueued_at": _now(), "data": "synthetic only"}
            if len(self.queue) >= self.capacity:
                if self.policy == "drop_oldest" and self.queue:
                    dropped = self.queue.popleft()
                    self.metrics["dropped_oldest"] += 1
                    self.queue.append(record)
                    self.metrics["accepted"] += 1
                    return {"accepted": True, "record_id": record["id"],
                            "dropped_oldest_id": dropped["id"],
                            **self.pressure(), "simulation": True}
                self.metrics["rejected_backpressure"] += 1
                return {"accepted": False, "record_id": record["id"],
                        "reason": "backpressure: queue full, retry later",
                        **self.pressure(), "simulation": True}
            self.queue.append(record)
            self.metrics["accepted"] += 1
            return {"accepted": True, "record_id": record["id"],
                    **self.pressure(), "simulation": True}

    @staticmethod
    def _is_poison(record: dict) -> str | None:
        payload = record.get("payload") or {}
        if payload.get("poison"):
            return "payload flagged poison (simulated corrupt record)"
        if "amount" not in payload:
            return "missing amount field (schema violation)"
        if not isinstance(payload.get("amount"), (int, float)):
            return "amount is not numeric (schema violation)"
        return None

    def process(self, max_records: int = 50) -> dict:
        """Consumer tick: process up to max_records, retry/DLQ poison."""
        processed, dead = [], []
        with self.lock:
            for _ in range(max(0, int(max_records))):
                if not self.queue:
                    break
                record = self.queue.popleft()
                reason = self._is_poison(record)
                if reason is None:
                    self.metrics["processed"] += 1
                    processed.append(record["id"])
                    continue
                record["attempts"] += 1
                self.metrics["failed_attempts"] += 1
                if record["attempts"] >= self.max_attempts:
                    entry = {**record, "failure_reason": reason,
                             "dead_lettered_at": _now(),
                             "data": "synthetic only"}
                    self.dead_letter.append(entry)
                    self.metrics["dead_lettered"] += 1
                    dead.append(record["id"])
                else:
                    self.queue.append(record)  # retry at the back
            return {"processed": len(processed), "processed_ids": processed,
                    "dead_lettered": len(dead), "dead_letter_ids": dead,
                    **self.pressure(), "simulation": True,
                    "data": "synthetic only"}

    def status(self) -> dict:
        with self.lock:
            return {"simulation": True,
                    "broker": "bounded in-process queue (backpressure sim)",
                    **self.pressure(),
                    "metrics": dict(self.metrics),
                    "dead_letter_count": len(self.dead_letter),
                    "max_attempts": self.max_attempts,
                    "note": "simulation only; no real Kafka/streaming "
                            "platform, no real bank traffic",
                    "data": "synthetic only"}

    def dead_letters(self, limit: int = 50) -> dict:
        with self.lock:
            items = self.dead_letter[-max(1, int(limit)):]
            return {"dead_letters": items, "count": len(self.dead_letter),
                    "simulation": True, "data": "synthetic only",
                    "note": "poison records parked after max retry "
                            "attempts; inspect before replay"}

    def replay_dead_letters(self, fix_poison: bool = True) -> dict:
        """Analyst replay: requeue DLQ records (optionally schema-fixed)."""
        replayed, still_dead = 0, []
        with self.lock:
            remaining = []
            for entry in self.dead_letter:
                if len(self.queue) >= self.capacity:
                    remaining.append(entry)
                    still_dead.append(entry["id"])
                    continue
                payload = dict(entry.get("payload") or {})
                if fix_poison:
                    payload.pop("poison", None)
                    payload.setdefault("amount", 0)
                    if not isinstance(payload.get("amount"), (int, float)):
                        payload["amount"] = 0
                self.queue.append({"id": entry["id"], "key": entry["key"],
                                   "payload": payload, "attempts": 0,
                                   "enqueued_at": _now(),
                                   "replayed": True,
                                   "data": "synthetic only"})
                replayed += 1
            self.dead_letter = remaining
            self.metrics["replayed"] += replayed
            return {"replayed": replayed, "still_dead": still_dead,
                    "fix_applied": bool(fix_poison), **self.pressure(),
                    "simulation": True, "data": "synthetic only"}

    def simulate(self, count: int = 120, consumer_rate: int = 40,
                 poison_every: int = 17) -> dict:
        """Burst producer vs slower consumer, then drain ticks."""
        count = max(1, min(int(count), 2000))
        consumer_rate = max(1, min(int(consumer_rate), 1000))
        poison_every = max(0, int(poison_every))
        accepted = rejected = 0
        peak = self.pressure()
        for i in range(count):
            payload = {"transaction_id": f"BP-SIM-{i + 1}",
                       "amount": 90000 if i % 5 == 0 else 1200 + i,
                       "channel": "upi"}
            if poison_every and (i + 1) % poison_every == 0:
                payload["poison"] = True
            result = self.publish(f"ACC-{1000 + i % 8}", payload)
            accepted += 1 if result["accepted"] else 0
            rejected += 0 if result["accepted"] else 1
            if result["utilization"] > peak["utilization"]:
                peak = {k: result[k] for k in
                        ("queue_depth", "capacity", "utilization",
                         "pressure_level", "policy", "advice")}
        ticks = []
        for _ in range(20):
            if not self.queue:
                break
            ticks.append(self.process(consumer_rate))
        return {"published": count, "accepted": accepted,
                "rejected_backpressure": rejected,
                "peak_pressure": peak,
                "consumer_rate_per_tick": consumer_rate,
                "drain_ticks": len(ticks),
                "processed_total": sum(t["processed"] for t in ticks),
                "dead_lettered_total": sum(t["dead_lettered"]
                                            for t in ticks),
                "status": self.status(), "simulation": True,
                "data": "synthetic only",
                "note": "burst-vs-consumer backpressure simulation; "
                        "rejected records were never silently dropped "
                        "under the reject policy"}


def fraud_ring_visualization(graph, min_size: int = 3) -> dict:
    """Nodes/edges/layout data a dashboard can draw as SVG/canvas.

    Deterministic circular layout per ring (no randomness, stable in
    tests). Edge types: transfer, shared_device, shared_ip.
    """
    base = fraud_rings(graph, min_size)
    suspects = {s["account"]: s for s in graph.suspects()}
    nodes, edges, seen_edges = [], [], set()
    ring_of = {}
    for r_idx, ring in enumerate(base["rings"]):
        cx, cy, radius = 200 + r_idx * 420, 220, 130
        members = ring["members"]
        for i, member in enumerate(members):
            angle = 2 * math.pi * i / max(1, len(members))
            ring_of[member] = ring["ring_id"]
            risk = suspects.get(member, {}).get("risk_score", 0)
            nodes.append({
                "id": member, "label": member, "ring_id": ring["ring_id"],
                "risk_score": risk,
                "size": 10 + min(20, risk // 5),
                "x": round(cx + radius * math.cos(angle), 1),
                "y": round(cy + radius * math.sin(angle), 1),
                "suspect": member in suspects})
    member_set = set(ring_of)
    for e in graph.edges:
        if e["src"] in member_set and e["dst"] in member_set:
            key = (e["src"], e["dst"], "transfer")
            if key in seen_edges:
                continue
            seen_edges.add(key)
            edges.append({"source": e["src"], "target": e["dst"],
                          "type": "transfer",
                          "amount_inr": round(e["amount"]),
                          "weight": max(1, min(8, int(e["amount"] // 50000) + 1))})
    for mapping, kind in ((graph.device_accounts, "shared_device"),
                          (graph.ip_accounts, "shared_ip")):
        for infra, accounts in mapping.items():
            inside = sorted(a for a in accounts if a in member_set)
            for other in inside[1:]:
                key = (inside[0], other, kind)
                if key in seen_edges:
                    continue
                seen_edges.add(key)
                edges.append({"source": inside[0], "target": other,
                              "type": kind, "infra": infra, "weight": 2})
    return {"nodes": nodes, "edges": edges,
            "node_count": len(nodes), "edge_count": len(edges),
            "rings": [{"ring_id": r["ring_id"], "size": r["size"],
                       "risk_score": r["risk_score"],
                       "internal_amount_inr": r["internal_amount_inr"]}
                      for r in base["rings"]],
            "ring_count": base["ring_count"],
            "layout": "deterministic circular per ring",
            "canvas": {"width": max(420, len(base["rings"]) * 420),
                       "height": 440},
            "legend": {"transfer": "money moved src -> dst",
                       "shared_device": "same device behind accounts",
                       "shared_ip": "same IP behind accounts",
                       "node_size": "bigger = higher suspect risk"},
            "svg_ready": True, "simulation": True,
            "data": "synthetic only",
            "note": "visualization data only; a ring is a review "
                    "signal, not proof of fraud"}


def ab_assignment(account_id: str, challenger_traffic: float = 0.2) -> str:
    """Stable hash bucketing: same account always lands in same variant."""
    if not 0 <= challenger_traffic <= 1:
        raise ValueError("challenger_traffic must be 0..1")
    bucket = int(hashlib.sha256(str(account_id).encode())
                 .hexdigest()[:8], 16) % 10000 / 10000
    return "challenger" if bucket < challenger_traffic else "champion"


def ab_test_simulation(registry, name: str, sample_size: int = 400,
                       challenger_traffic: float = 0.2,
                       seed: int = 42) -> dict | None:
    """Champion vs challenger A/B simulation on synthetic outcomes.

    Outcomes are generated from each version's synthetic registry
    metrics; no real traffic is split and no customer is affected.
    """
    compare = registry.compare(name)
    champion, challenger = compare["champion"], compare["challenger"]
    if not champion or not challenger:
        return None
    if not 0 < challenger_traffic < 1:
        raise ValueError("challenger_traffic must be between 0 and 1")
    sample_size = max(10, min(int(sample_size), 10000))
    rng = random.Random(seed)
    stats = {v: {"variant": v, "assigned": 0, "fraud_caught": 0,
                 "fraud_missed": 0, "false_positives": 0,
                 "true_negatives": 0}
             for v in ("champion", "challenger")}
    versions = {"champion": champion, "challenger": challenger}
    for i in range(sample_size):
        variant = ab_assignment(f"ACC-AB-{i}", challenger_traffic)
        metrics = versions[variant]["metrics"]
        is_fraud = rng.random() < 0.08  # synthetic fraud base rate
        caught = rng.random() < metrics.get("recall", 0.85)
        false_alarm = rng.random() < (1 - metrics.get("precision", 0.9)) * 0.1
        s = stats[variant]
        s["assigned"] += 1
        if is_fraud and caught:
            s["fraud_caught"] += 1
        elif is_fraud:
            s["fraud_missed"] += 1
        elif false_alarm:
            s["false_positives"] += 1
        else:
            s["true_negatives"] += 1
    for variant, s in stats.items():
        tp, fp = s["fraud_caught"], s["false_positives"]
        fn = s["fraud_missed"]
        s["version"] = versions[variant]["version"]
        s["precision"] = round(tp / (tp + fp), 4) if tp + fp else 0.0
        s["recall"] = round(tp / (tp + fn), 4) if tp + fn else 0.0
        s["f1"] = (round(2 * s["precision"] * s["recall"]
                         / (s["precision"] + s["recall"]), 4)
                   if s["precision"] + s["recall"] else 0.0)
        s["false_positive_rate"] = round(
            fp / s["assigned"], 4) if s["assigned"] else 0.0
    min_sample = 100
    delta_f1 = round(stats["challenger"]["f1"] - stats["champion"]["f1"], 4)
    enough = min(stats["champion"]["assigned"],
                 stats["challenger"]["assigned"]) >= min_sample
    if not enough:
        recommendation = "inconclusive: sample too small, keep collecting"
        winner = None
    elif delta_f1 >= 0.01:
        recommendation = ("challenger ahead on synthetic F1; analyst "
                          "approval required before any promotion")
        winner = "challenger"
    elif delta_f1 <= -0.01:
        recommendation = "champion stays; challenger not better"
        winner = "champion"
    else:
        recommendation = "no meaningful difference; keep champion"
        winner = None
    return {"model": name, "sample_size": sample_size,
            "challenger_traffic": challenger_traffic, "seed": seed,
            "variants": stats, "delta_f1_challenger_minus_champion": delta_f1,
            "winner": winner, "recommendation": recommendation,
            "auto_promoted": False, "simulation": True,
            "data": "synthetic only",
            "note": "synthetic outcome simulation from registry metrics; "
                    "no real traffic split, no customer affected, "
                    "promotion always needs analyst approval"}


_SEVERITY_WEIGHT = {"CRITICAL": 40, "HIGH": 25, "MEDIUM": 12, "LOW": 5}


def correlate_alerts(alerts: list[dict], window_minutes: int = 60) -> dict:
    """Group related alerts so analysts see one incident, not 50 rows.

    Correlation keys: same account, same alert type burst, shared
    severity escalation on one account. Deterministic, explainable.
    """
    window_minutes = max(1, min(int(window_minutes), 1440))
    by_account: dict[str, list[dict]] = defaultdict(list)
    by_type: dict[str, list[dict]] = defaultdict(list)
    for alert in alerts or []:
        if alert.get("account_id"):
            by_account[alert["account_id"]].append(alert)
        if alert.get("type"):
            by_type[alert["type"]].append(alert)

    def _span_minutes(group: list[dict]) -> float | None:
        times = [t for t in (_parse_ts(a.get("ts") or a.get("created_at"))
                             for a in group) if t]
        if len(times) < 2:
            return 0.0 if times else None
        return round((max(times) - min(times)).total_seconds() / 60, 1)

    clusters = []
    clustered_ids: set = set()
    for account, group in sorted(by_account.items()):
        if len(group) < 2:
            continue
        span = _span_minutes(group)
        severities = sorted({a.get("severity", "LOW") for a in group})
        types = sorted({a.get("type", "UNKNOWN") for a in group})
        score = min(100, sum(_SEVERITY_WEIGHT.get(a.get("severity"), 5)
                             for a in group)
                    + (15 if span is not None and span <= window_minutes
                       else 0)
                    + (10 if len(types) >= 2 else 0))
        ids = [a.get("id") for a in group]
        clustered_ids.update(i for i in ids if i is not None)
        clusters.append({
            "cluster_id": f"CORR-ACC-{account}", "kind": "same_account",
            "account_id": account, "alert_ids": ids,
            "alert_count": len(group), "types": types,
            "severities": severities, "span_minutes": span,
            "within_window": bool(span is not None
                                  and span <= window_minutes),
            "correlation_score": score,
            "hypothesis": ("one account generating repeated alerts: "
                           "possible account takeover or mule activity; "
                           "review the account journey first"),
            "recommended_action": ("open one case for the account, "
                                   "link these alerts, check risk journey"),
            "dedupe_suggestion": (f"{len(group)} alerts -> 1 case; "
                                  "keep highest severity as primary")})
    for alert_type, group in sorted(by_type.items()):
        accounts = sorted({a.get("account_id") for a in group
                           if a.get("account_id")})
        span = _span_minutes(group)
        if len(group) < 3 or len(accounts) < 3:
            continue
        if span is not None and span > window_minutes:
            continue
        score = min(100, len(group) * 8 + len(accounts) * 6
                    + max(_SEVERITY_WEIGHT.get(a.get("severity"), 5)
                          for a in group))
        ids = [a.get("id") for a in group]
        clustered_ids.update(i for i in ids if i is not None)
        clusters.append({
            "cluster_id": f"CORR-TYPE-{alert_type}", "kind": "type_burst",
            "alert_type": alert_type, "alert_ids": ids,
            "alert_count": len(group), "accounts": accounts,
            "account_count": len(accounts), "span_minutes": span,
            "within_window": True, "correlation_score": score,
            "hypothesis": ("many accounts, same alert type, short "
                           "window: possible coordinated attack wave "
                           "(e.g. credential stuffing)"),
            "recommended_action": ("treat as one incident; check shared "
                                   "IP/device and threat intel"),
            "dedupe_suggestion": (f"{len(group)} alerts -> 1 incident; "
                                  "notify SOC lead")})
    clusters.sort(key=lambda c: c["correlation_score"], reverse=True)
    total = len(alerts or [])
    return {"clusters": clusters, "cluster_count": len(clusters),
            "alerts_total": total,
            "alerts_in_clusters": len(clustered_ids),
            "alerts_uncorrelated": max(0, total - len(clustered_ids)),
            "window_minutes": window_minutes,
            "method": "same-account + same-type burst correlation",
            "simulation": True, "data": "synthetic only",
            "note": "correlation is an analyst triage aid; grouped "
                    "alerts are not proof of a coordinated attack"}
