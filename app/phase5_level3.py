"""Phase 5 Upgrade Level 3 (v1.6.0, carried into v1.7.0): stream schema registry simulation,
fraud-ring temporal evolution, model fairness audit simulation, and SOC
shift handover report.

Synthetic/defensive prototype only. No real Kafka/schema registry, bank
system, customer, protected-attribute data, or ML training data is used.
Schema compatibility, fairness metrics and ring evolution here are
transparent in-process simulations of the real concepts, not claims
about a production streaming platform, a trained model, or fairness
certification. Ring evolution and handover watchlists are analyst
review aids, never proof of fraud.
"""
from __future__ import annotations

import hashlib
import json
import random
import threading
from collections import Counter, defaultdict
from datetime import datetime, timezone

from .graph import MuleGraph
from .phase5 import fraud_rings
from .phase5_level2 import sla_escalation_plan

VERSION = "1.6.0"
PHASE = "phase-5-upgrade-level-3"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _checksum(payload) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                     default=str).encode()).hexdigest()


# --------------------------------------------------------------------------
# 1. Stream schema registry simulation
# --------------------------------------------------------------------------
FIELD_TYPES = {"string", "number", "integer", "boolean", "object", "array"}
COMPATIBILITY_MODES = {"BACKWARD", "FORWARD", "FULL", "NONE"}


def _clean_fields(fields) -> dict:
    """Normalise a field spec: {name: {type, required, default?}}.

    A bare string value is shorthand for a required field of that type.
    Unknown types are rejected so schemas never invent types silently.
    """
    if not isinstance(fields, dict) or not fields:
        raise ValueError("fields must be a non-empty object")
    cleaned = {}
    for name, spec in fields.items():
        if isinstance(spec, str):
            spec = {"type": spec, "required": True}
        if not isinstance(spec, dict):
            raise ValueError(f"field {name} spec must be an object or type")
        ftype = str(spec.get("type", "")).lower()
        if ftype not in FIELD_TYPES:
            raise ValueError(
                f"field {name} type must be one of {sorted(FIELD_TYPES)}")
        entry = {"type": ftype,
                 "required": bool(spec.get("required", True))}
        if "default" in spec:
            entry["default"] = spec["default"]
        cleaned[str(name)] = entry
    return cleaned


def compatibility_report(old_fields: dict, new_fields: dict,
                         mode: str = "BACKWARD") -> dict:
    """Compatibility check between two schema versions (simulation).

    Simplified Avro-style rules, stated plainly:
    - BACKWARD (new reader reads old data): adding an optional field or
      a field with a default is fine; adding a required field without a
      default breaks; removing a field is fine; changing a type breaks.
    - FORWARD (old reader reads new data): adding a field is fine;
      removing a required field breaks (old reader expects it);
      changing a type breaks.
    - FULL: both directions must hold. NONE: anything goes (reported).
    """
    mode = str(mode).upper()
    if mode not in COMPATIBILITY_MODES:
        raise ValueError(
            f"compatibility must be one of {sorted(COMPATIBILITY_MODES)}")
    old, new = _clean_fields(old_fields), _clean_fields(new_fields)
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    type_changed = sorted(
        name for name in set(old) & set(new)
        if old[name]["type"] != new[name]["type"])
    backward_breaks, forward_breaks = [], []
    for name in added:
        if new[name]["required"] and "default" not in new[name]:
            backward_breaks.append(
                f"added required field '{name}' without default: "
                "new reader cannot read old data")
    for name in removed:
        if old[name]["required"]:
            forward_breaks.append(
                f"removed required field '{name}': "
                "old reader expects it in new data")
    for name in type_changed:
        msg = (f"field '{name}' type changed "
               f"{old[name]['type']} -> {new[name]['type']}")
        backward_breaks.append(msg)
        forward_breaks.append(msg)
    compatible = {
        "BACKWARD": not backward_breaks,
        "FORWARD": not forward_breaks,
        "FULL": not backward_breaks and not forward_breaks,
        "NONE": True,
    }[mode]
    return {"mode": mode, "compatible": compatible,
            "added_fields": added, "removed_fields": removed,
            "type_changed_fields": type_changed,
            "backward_breaks": backward_breaks,
            "forward_breaks": forward_breaks,
            "simulation": True, "data": "synthetic only",
            "note": "simplified Avro-style compatibility simulation; "
                    "no real schema registry"}


class SchemaRegistry:
    """In-process schema registry simulation with compatibility gates.

    Subjects hold ordered versions; registering a new version is
    refused (with reasons) when it breaks the subject's compatibility
    mode against the latest version. Payload validation checks required
    fields and JSON types; unknown fields are reported, never dropped
    silently.
    """

    def __init__(self):
        self.subjects: dict[str, dict] = {}
        self.lock = threading.Lock()
        self._seed()

    def _seed(self):
        base = {
            "transaction_id": {"type": "string", "required": True},
            "from_account": {"type": "string", "required": True},
            "to_account": {"type": "string", "required": True},
            "amount": {"type": "number", "required": True},
            "decision": {"type": "string", "required": True},
        }
        self.register("transactions-value", base, "BACKWARD")
        v2 = dict(base)
        v2["channel"] = {"type": "string", "required": False,
                         "default": "net_banking"}
        v2["risk_score"] = {"type": "integer", "required": False,
                            "default": 0}
        self.register("transactions-value", v2, "BACKWARD")
        self.register("alerts-value", {
            "alert_id": {"type": "integer", "required": True},
            "account_id": {"type": "string", "required": True},
            "priority": {"type": "string", "required": True},
            "status": {"type": "string", "required": True},
        }, "FULL")

    def register(self, subject: str, fields: dict,
                 compatibility: str = "BACKWARD") -> dict:
        subject = str(subject).strip()
        if not subject:
            raise ValueError("subject is required")
        mode = str(compatibility).upper()
        if mode not in COMPATIBILITY_MODES:
            raise ValueError(
                f"compatibility must be one of "
                f"{sorted(COMPATIBILITY_MODES)}")
        cleaned = _clean_fields(fields)
        with self.lock:
            entry = self.subjects.setdefault(
                subject, {"compatibility": mode, "versions": []})
            check = None
            if entry["versions"]:
                latest = entry["versions"][-1]
                check = compatibility_report(
                    latest["fields"], cleaned, entry["compatibility"])
                if not check["compatible"]:
                    return {"registered": False, "subject": subject,
                            "compatibility": entry["compatibility"],
                            "check": check,
                            "reason": "incompatible with latest version "
                                      f"v{latest['version']} under "
                                      f"{entry['compatibility']}",
                            "simulation": True, "data": "synthetic only"}
            version = len(entry["versions"]) + 1
            record = {"subject": subject, "version": version,
                      "fields": cleaned,
                      "compatibility": entry["compatibility"],
                      "fingerprint": _checksum(
                          {"subject": subject, "fields": cleaned}),
                      "registered_at": _now().isoformat(),
                      "simulation": True, "data": "synthetic only"}
            entry["versions"].append(record)
            return {"registered": True, **record, "check": check}

    def check(self, subject: str, fields: dict,
              compatibility: str | None = None) -> dict:
        """Dry-run compatibility check against the latest version."""
        with self.lock:
            entry = self.subjects.get(str(subject))
            if not entry or not entry["versions"]:
                return {"subject": subject, "exists": False,
                        "compatible": True,
                        "note": "new subject; first version always "
                                "registers",
                        "simulation": True, "data": "synthetic only"}
            mode = compatibility or entry["compatibility"]
            latest = entry["versions"][-1]
            return {"subject": subject, "exists": True,
                    "against_version": latest["version"],
                    **compatibility_report(latest["fields"], fields, mode)}

    def get(self, subject: str, version: int | None = None) -> dict | None:
        with self.lock:
            entry = self.subjects.get(str(subject))
            if not entry or not entry["versions"]:
                return None
            if version is None:
                return dict(entry["versions"][-1])
            for record in entry["versions"]:
                if record["version"] == int(version):
                    return dict(record)
            return None

    def list_subjects(self) -> dict:
        with self.lock:
            subjects = [{
                "subject": name,
                "compatibility": entry["compatibility"],
                "versions": len(entry["versions"]),
                "latest_version": entry["versions"][-1]["version"],
                "latest_fingerprint":
                    entry["versions"][-1]["fingerprint"],
            } for name, entry in sorted(self.subjects.items())]
        return {"subjects": subjects, "subject_count": len(subjects),
                "simulation": True, "data": "synthetic only",
                "note": "in-process schema registry simulation; "
                        "no real registry service"}

    def validate_payload(self, subject: str, payload: dict,
                         version: int | None = None) -> dict:
        record = self.get(subject, version)
        if record is None:
            raise ValueError(f"schema not found: {subject} "
                             f"v{version or 'latest'}")
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        type_checks = {
            "string": lambda v: isinstance(v, str),
            "number": lambda v: isinstance(v, (int, float))
            and not isinstance(v, bool),
            "integer": lambda v: isinstance(v, int)
            and not isinstance(v, bool),
            "boolean": lambda v: isinstance(v, bool),
            "object": lambda v: isinstance(v, dict),
            "array": lambda v: isinstance(v, list),
        }
        errors, warnings = [], []
        for name, spec in record["fields"].items():
            if name not in payload:
                if spec["required"] and "default" not in spec:
                    errors.append(f"missing required field '{name}'")
                continue
            if not type_checks[spec["type"]](payload[name]):
                errors.append(
                    f"field '{name}' must be {spec['type']}, got "
                    f"{type(payload[name]).__name__}")
        for name in sorted(set(payload) - set(record["fields"])):
            warnings.append(f"unknown field '{name}' not in schema "
                            "(reported, not dropped)")
        return {"subject": subject, "version": record["version"],
                "valid": not errors, "errors": errors,
                "warnings": warnings,
                "simulation": True, "data": "synthetic only"}


# --------------------------------------------------------------------------
# 2. Fraud-ring temporal evolution
# --------------------------------------------------------------------------
def _edge_ts(edge) -> datetime | None:
    ts = edge.get("ts")
    if isinstance(ts, datetime):
        return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    if ts:
        try:
            parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except ValueError:
            return None
        return parsed if parsed.tzinfo else parsed.replace(
            tzinfo=timezone.utc)
    return None


def fraud_ring_evolution(graph, windows: int = 4,
                         min_size: int = 3) -> dict:
    """How fraud rings form and grow over time (cumulative snapshots).

    The edge timeline is split into ``windows`` equal time buckets; at
    each bucket end the ring detection runs on all edges seen so far.
    Rings are tracked across snapshots by member overlap (Jaccard), so
    formed/expanded/stable events and member growth are explicit.
    Review signal, not proof.
    """
    windows = max(2, min(int(windows), 12))
    min_size = max(2, min(int(min_size), 50))
    edges = [(ts, e) for e in graph.edges if (ts := _edge_ts(e))]
    if not edges:
        return {"snapshots": [], "events": [], "rings_tracked": 0,
                "windows": windows, "min_size": min_size,
                "data": "synthetic only",
                "note": "no timestamped edges yet; score transactions "
                        "or run the demo first"}
    edges.sort(key=lambda pair: pair[0])
    start, end = edges[0][0], edges[-1][0]
    span = max((end - start).total_seconds(), 1.0)
    snapshots, events = [], []
    tracked: list[dict] = []  # {track_id, members, first_seen, history}
    for w in range(windows):
        cutoff = start.timestamp() + span * (w + 1) / windows
        upto = [e for ts, e in edges if ts.timestamp() <= cutoff]
        window_edges = [e for ts, e in edges
                        if start.timestamp() + span * w / windows
                        < ts.timestamp() <= cutoff] if w else upto
        snapshot_graph = MuleGraph()
        for e in upto:
            snapshot_graph.record(e["src"], e["dst"], e["amount"],
                                  _edge_ts(e), device=e.get("device"),
                                  ip=e.get("ip"))
        rings = fraud_rings(snapshot_graph, min_size)["rings"]
        snapshot_rings = []
        for ring in rings:
            members = set(ring["members"])
            best, best_overlap = None, 0.0
            for item in tracked:
                union = members | item["members"]
                overlap = (len(members & item["members"]) / len(union)
                           if union else 0.0)
                if overlap > best_overlap:
                    best, best_overlap = item, overlap
            if best is None or best_overlap < 0.3:
                best = {"track_id": f"TRACK-{len(tracked) + 1}",
                        "members": set(), "first_seen_window": w + 1,
                        "history": []}
                tracked.append(best)
                event = "formed"
            elif members - best["members"]:
                event = "expanded"
            elif best["members"] - members:
                event = "changed"
            else:
                event = "stable"
            new_members = sorted(members - best["members"])
            best["members"] = members
            best["last_seen_window"] = w + 1
            best["history"].append(
                {"window": w + 1, "size": ring["size"],
                 "risk_score": ring["risk_score"], "event": event})
            events.append({"window": w + 1, "track_id": best["track_id"],
                           "event": event, "size": ring["size"],
                           "new_members": new_members,
                           "risk_score": ring["risk_score"]})
            snapshot_rings.append({
                "track_id": best["track_id"], "ring_id": ring["ring_id"],
                "members": ring["members"], "size": ring["size"],
                "risk_score": ring["risk_score"],
                "internal_amount_inr": ring["internal_amount_inr"],
                "event": event, "new_members": new_members})
        snapshots.append({
            "window": w + 1,
            "window_end": datetime.fromtimestamp(
                cutoff, tz=timezone.utc).isoformat(),
            "edges_cumulative": len(upto),
            "edges_in_window": len(window_edges),
            "amount_in_window_inr": round(
                sum(e["amount"] for e in window_edges)),
            "ring_count": len(snapshot_rings),
            "rings": snapshot_rings})
    final = [{
        "track_id": item["track_id"],
        "members": sorted(item["members"]),
        "final_size": len(item["members"]),
        "first_seen_window": item["first_seen_window"],
        "last_seen_window": item.get("last_seen_window"),
        "history": item["history"],
        "growth": (item["history"][-1]["size"]
                   - item["history"][0]["size"]),
    } for item in tracked]
    return {"snapshots": snapshots, "events": events,
            "tracked_rings": final, "rings_tracked": len(final),
            "windows": windows, "min_size": min_size,
            "timeline_start": start.isoformat(),
            "timeline_end": end.isoformat(),
            "method": "cumulative snapshots + Jaccard member-overlap "
                      "tracking",
            "data": "synthetic only",
            "note": "temporal review signal, not proof of fraud"}


# --------------------------------------------------------------------------
# 3. Model fairness audit simulation
# --------------------------------------------------------------------------
# Operational cohorts only (channel / account age) — no protected
# attributes are used or simulated as scoring inputs.
FAIRNESS_COHORTS = [
    {"group": "upi_new_accounts", "share": 0.30, "fraud_rate": 0.06,
     "detect_rate": 0.90, "false_flag_rate": 0.045},
    {"group": "upi_established", "share": 0.30, "fraud_rate": 0.06,
     "detect_rate": 0.92, "false_flag_rate": 0.020},
    {"group": "imps_rtgs", "share": 0.20, "fraud_rate": 0.06,
     "detect_rate": 0.91, "false_flag_rate": 0.025},
    {"group": "card_channel", "share": 0.20, "fraud_rate": 0.06,
     "detect_rate": 0.89, "false_flag_rate": 0.030},
]
FOUR_FIFTHS_THRESHOLD = 0.8
FPR_GAP_REVIEW = 0.02
TPR_GAP_REVIEW = 0.05


def _group_metrics(name: str, tp: int, fp: int, tn: int, fn: int) -> dict:
    total = tp + fp + tn + fn
    def rate(num, den):
        return round(num / den, 4) if den else 0.0
    return {"group": name, "total": total, "tp": tp, "fp": fp,
            "tn": tn, "fn": fn,
            "selection_rate": rate(tp + fp, total),
            "true_positive_rate": rate(tp, tp + fn),
            "false_positive_rate": rate(fp, fp + tn),
            "precision": rate(tp, tp + fp)}


def fairness_audit(model_name: str = "isolation-forest",
                   sample_size: int = 4000, seed: int = 42,
                   groups: list[dict] | None = None) -> dict:
    """Fairness audit over synthetic operational cohorts (simulation).

    Either generates a deterministic synthetic sample per cohort or
    audits caller-supplied confusion counts ({group,tp,fp,tn,fn}).
    Reports demographic-parity (selection rate) gap, equal-opportunity
    (TPR) gap, FPR gap and the four-fifths ratio, with a plain
    pass/review verdict. This is a simulation aid, not a fairness
    certification and not evidence about real customers.
    """
    sample_size = max(100, min(int(sample_size), 100_000))
    rows = []
    if groups:
        for item in groups:
            try:
                counts = {k: int(item[k]) for k in ("tp", "fp", "tn", "fn")}
            except (KeyError, TypeError, ValueError):
                raise ValueError(
                    "each group needs integer tp/fp/tn/fn counts")
            if any(v < 0 for v in counts.values()) \
                    or sum(counts.values()) == 0:
                raise ValueError("group counts must be >= 0 and non-empty")
            rows.append(_group_metrics(str(item.get("group", "group")),
                                       **counts))
        source = "caller-supplied synthetic counts"
    else:
        rng = random.Random(int(seed))
        for cohort in FAIRNESS_COHORTS:
            n = max(10, round(sample_size * cohort["share"]))
            tp = fp = tn = fn = 0
            for _ in range(n):
                fraud = rng.random() < cohort["fraud_rate"]
                flagged = rng.random() < (
                    cohort["detect_rate"] if fraud
                    else cohort["false_flag_rate"])
                if fraud and flagged:
                    tp += 1
                elif fraud:
                    fn += 1
                elif flagged:
                    fp += 1
                else:
                    tn += 1
            rows.append(_group_metrics(cohort["group"], tp, fp, tn, fn))
        source = f"deterministic synthetic sample (seed {seed})"
    if len(rows) < 2:
        raise ValueError("fairness audit needs at least two groups")
    def gap(key):
        values = [r[key] for r in rows]
        return round(max(values) - min(values), 4)
    selection = [r["selection_rate"] for r in rows]
    four_fifths = (round(min(selection) / max(selection), 4)
                   if max(selection) else 1.0)
    findings = []
    if four_fifths < FOUR_FIFTHS_THRESHOLD:
        findings.append(
            f"four-fifths ratio {four_fifths} < "
            f"{FOUR_FIFTHS_THRESHOLD}: selection rates differ enough "
            "to review thresholds per cohort")
    if gap("false_positive_rate") > FPR_GAP_REVIEW:
        worst = max(rows, key=lambda r: r["false_positive_rate"])
        findings.append(
            f"FPR gap {gap('false_positive_rate')}: "
            f"'{worst['group']}' customers are false-flagged most "
            f"({worst['false_positive_rate']}) — review step-up "
            "friction for that cohort")
    if gap("true_positive_rate") > TPR_GAP_REVIEW:
        findings.append(
            f"TPR (equal-opportunity) gap "
            f"{gap('true_positive_rate')}: fraud detection is uneven "
            "across cohorts")
    return {"model": model_name, "groups": rows,
            "group_count": len(rows),
            "demographic_parity_gap": gap("selection_rate"),
            "equal_opportunity_gap": gap("true_positive_rate"),
            "false_positive_rate_gap": gap("false_positive_rate"),
            "four_fifths_ratio": four_fifths,
            "thresholds": {"four_fifths_min": FOUR_FIFTHS_THRESHOLD,
                           "fpr_gap_review": FPR_GAP_REVIEW,
                           "tpr_gap_review": TPR_GAP_REVIEW},
            "verdict": "review" if findings else "pass",
            "findings": findings or [
                "no cohort gap crossed the review thresholds in "
                "this synthetic sample"],
            "source": source, "simulation": True,
            "data": "synthetic only",
            "note": "operational cohorts only (channel/account age); "
                    "no protected attributes used. Simulation aid, "
                    "not fairness certification or real-customer "
                    "evidence"}


# --------------------------------------------------------------------------
# 4. SOC shift handover report
# --------------------------------------------------------------------------
def shift_handover_report(store, tenant_id: str, shift: str = "night",
                          outgoing: str = "outgoing-analyst",
                          incoming: str = "incoming-analyst",
                          now: datetime | None = None) -> dict:
    """Shift handover summary for the incoming SOC analyst.

    Tenant-scoped snapshot: queue state, SLA risk (reusing the Level 2
    escalation plan), open cases, recent decision mix, top watchlist
    accounts, recent audit actions and concrete next actions. Comes
    with a Markdown rendering for copy-paste into a shift log.
    """
    now = now or _now()
    alerts = store.alerts(tenant_id=tenant_id, limit=500)
    queue = store.queue_summary(tenant_id)
    stats = store.stats(tenant_id)
    cases = store.cases(tenant_id=tenant_id)
    open_cases = [c for c in cases if c.get("status") == "OPEN"]
    sla = sla_escalation_plan(alerts, now=now)
    open_alerts = [a for a in alerts if a.get("status") == "OPEN"]
    by_priority = Counter(a.get("priority") or "P2" for a in open_alerts)
    watchlist = Counter(a.get("account_id") for a in open_alerts
                        if a.get("account_id"))
    recent = store.recent_decisions(100, tenant_id)
    decision_mix = Counter(d.get("decision") for d in recent)
    audit_actions = Counter(
        row.get("action") for row in store.audit(limit=50))
    next_actions = []
    if sla["breached"]:
        next_actions.append(
            f"Work {sla['breached']} SLA-breached alert(s) first "
            "(see escalation plan).")
    if sla["unassigned_p1"]:
        next_actions.append(
            f"Assign {sla['unassigned_p1']} unassigned P1 alert(s) "
            "immediately.")
    if sla["near_breach"]:
        next_actions.append(
            f"Watch {sla['near_breach']} alert(s) near SLA breach "
            "(15-minute window).")
    if open_cases:
        next_actions.append(
            f"Review {len(open_cases)} open case(s), oldest first.")
    if watchlist:
        top_account, top_count = watchlist.most_common(1)[0]
        next_actions.append(
            f"Watch account {top_account}: {top_count} open alert(s).")
    if not next_actions:
        next_actions.append(
            "Queue is clear; monitor live feed and run the demo/"
            "scenario checks once this shift.")
    report = {
        "shift": shift, "outgoing": outgoing, "incoming": incoming,
        "tenant_id": tenant_id, "generated_at": now.isoformat(),
        "queue": queue,
        "open_by_priority": dict(sorted(by_priority.items())),
        "sla": {"breached": sla["breached"],
                "near_breach": sla["near_breach"],
                "unassigned_p1": sla["unassigned_p1"],
                "top_actions": sla["actions"][:5]},
        "open_cases": [{"id": c["id"], "title": c.get("title"),
                        "priority": c.get("priority"),
                        "alert_count": c.get("alert_count", 0),
                        "assignee": c.get("assignee")}
                       for c in open_cases[:10]],
        "open_case_count": len(open_cases),
        "decision_mix_recent_100": dict(decision_mix),
        "stats": stats,
        "watchlist": [{"account_id": acc, "open_alerts": count}
                      for acc, count in watchlist.most_common(5)],
        "recent_audit_actions": dict(audit_actions.most_common(8)),
        "next_actions": next_actions,
        "data": "synthetic only",
        "note": "handover snapshot of synthetic SOC state; watchlist "
                "is a review aid, not proof of fraud",
    }
    report["markdown"] = _handover_markdown(report)
    report["checksum"] = _checksum(
        {k: v for k, v in report.items() if k != "markdown"})
    return report


def _handover_markdown(report: dict) -> str:
    q, sla = report["queue"], report["sla"]
    lines = [
        f"# SOC Shift Handover — {report['shift']} shift",
        "",
        f"- From: {report['outgoing']} → To: {report['incoming']}",
        f"- Tenant: {report['tenant_id']} · Generated: "
        f"{report['generated_at']}",
        "- Data: synthetic only (prototype)",
        "",
        "## Queue",
        f"- Open alerts: {q['open']} (P1: {q['p1_open']}, "
        f"unassigned: {q['unassigned_open']}, "
        f"SLA breached: {q['sla_breached_open']})",
        f"- Open by priority: {report['open_by_priority'] or 'none'}",
        f"- Open cases: {report['open_case_count']}",
        "",
        "## SLA risk",
        f"- Breached: {sla['breached']} · Near breach: "
        f"{sla['near_breach']} · Unassigned P1: "
        f"{sla['unassigned_p1']}",
        "",
        "## Watchlist (open alerts per account)",
    ]
    if report["watchlist"]:
        lines += [f"- {w['account_id']}: {w['open_alerts']} open"
                  for w in report["watchlist"]]
    else:
        lines.append("- none")
    lines += ["", "## Next actions"]
    lines += [f"{i}. {action}"
              for i, action in enumerate(report["next_actions"], 1)]
    lines += ["", "_Synthetic-data prototype handover; review aid, "
              "not proof of fraud._"]
    return "\n".join(lines) + "\n"
