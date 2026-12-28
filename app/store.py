"""SQLite persistence for decisions, alerts and audit (stdlib only)."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone


class Store:
    def __init__(self, path: str = ":memory:") -> None:
        self._lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS decisions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT, account_id TEXT, amount REAL,
                score INTEGER, decision TEXT, signals_json TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS alerts(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT, severity TEXT, account_id TEXT, transaction_id TEXT,
                status TEXT DEFAULT 'OPEN', analyst_action TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS audit_log(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT, action TEXT, entity TEXT, detail TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS alert_notes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER, actor TEXT, note TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS cases(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, status TEXT DEFAULT 'OPEN', priority TEXT DEFAULT 'P2',
                assignee TEXT, account_id TEXT, summary TEXT,
                created_ts TEXT, updated_ts TEXT);
            CREATE TABLE IF NOT EXISTS case_alerts(
                case_id INTEGER, alert_id INTEGER,
                PRIMARY KEY(case_id, alert_id));
            CREATE TABLE IF NOT EXISTS threat_intel_entries(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                network TEXT UNIQUE, source TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS signal_weights(
                rule TEXT PRIMARY KEY, adjustment INTEGER DEFAULT 0,
                confirmations INTEGER DEFAULT 0, releases INTEGER DEFAULT 0,
                updated_ts TEXT);
            CREATE TABLE IF NOT EXISTS feedback_log(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER, action TEXT, rule TEXT,
                old_adjustment INTEGER, new_adjustment INTEGER,
                actor TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS webhook_deliveries(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT, delivered INTEGER, status INTEGER,
                signed INTEGER, error TEXT, ts TEXT);
            """
        )
        # v0.2 alert-workflow columns (migration-safe for existing DBs)
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(alerts)")}
        for col, ddl in [("assignee", "TEXT"), ("priority", "TEXT DEFAULT 'P2'"),
                         ("sla_due", "TEXT"), ("updated_ts", "TEXT"),
                         ("escalations", "INTEGER DEFAULT 0")]:
            if col not in cols:
                self.db.execute(f"ALTER TABLE alerts ADD COLUMN {col} {ddl}")
        # v0.5 multi-tenant isolation columns (migration-safe)
        for table in ("decisions", "alerts", "cases"):
            cols = {r[1] for r in self.db.execute(f"PRAGMA table_info({table})")}
            if "tenant_id" not in cols:
                self.db.execute(
                    f"ALTER TABLE {table} ADD COLUMN tenant_id TEXT DEFAULT 'default-bank'")
        self.db.commit()

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def save_decision(self, txn_id: str, account_id: str, amount: float,
                      score: int, decision: str, signals: list,
                      tenant_id: str = "default-bank") -> None:
        with self._lock:
            self.db.execute(
                "INSERT INTO decisions(transaction_id,account_id,amount,score,decision,signals_json,ts,tenant_id)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (txn_id, account_id, amount, score, decision, json.dumps(signals), self._now(), tenant_id))
            if decision in ("HOLD", "BLOCK"):
                severity = "CRITICAL" if decision == "BLOCK" else "HIGH"
                sla = (datetime.now(timezone.utc)
                       + timedelta(minutes=15 if severity == "CRITICAL" else 60)).isoformat()
                self.db.execute(
                    "INSERT INTO alerts(type,severity,account_id,transaction_id,ts,priority,sla_due,updated_ts,tenant_id)"
                    " VALUES(?,?,?,?,?,?,?,?,?)",
                    ("TRANSACTION_RISK", severity, account_id, txn_id, self._now(),
                     "P1" if severity == "CRITICAL" else "P2", sla, self._now(), tenant_id))
            self.db.commit()

    def alerts(self, status: str | None = None,
               tenant_id: str | None = None) -> list[dict]:
        q = "SELECT * FROM alerts WHERE 1=1"
        args_list: list = []
        if status:
            q += " AND status=?"; args_list.append(status)
        if tenant_id:
            q += " AND tenant_id=?"; args_list.append(tenant_id)
        args = tuple(args_list)
        q += " ORDER BY id DESC LIMIT 100"
        return [dict(r) for r in self.db.execute(q, args)]

    TERMINAL = {"RELEASED", "CONFIRMED_FRAUD", "FROZEN"}

    def alert_detail(self, alert_id: int,
                     tenant_id: str | None = None) -> dict | None:
        if tenant_id:
            row = self.db.execute(
                "SELECT * FROM alerts WHERE id=? AND tenant_id=?",
                (alert_id, tenant_id)).fetchone()
        else:
            row = self.db.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone()
        if row is None:
            return None
        alert = dict(row)
        alert["notes"] = [dict(r) for r in self.db.execute(
            "SELECT actor,note,ts FROM alert_notes WHERE alert_id=? ORDER BY id",
            (alert_id,))]
        alert["sla_breached"] = bool(
            alert.get("sla_due") and alert["status"] == "OPEN"
            and alert["sla_due"] < self._now())
        return alert

    def alert_action(self, alert_id: int, action: str, actor: str = "analyst",
                     assignee: str | None = None, note: str | None = None,
                     tenant_id: str | None = None) -> dict | None:
        """Workflow: release/confirm_fraud/freeze (terminal), assign,
        escalate (priority up + SLA halved), note. Terminal alerts only
        accept notes — no silent re-opening."""
        with self._lock:
            if tenant_id:
                row = self.db.execute(
                    "SELECT * FROM alerts WHERE id=? AND tenant_id=?",
                    (alert_id, tenant_id)).fetchone()
            else:
                row = self.db.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone()
            if row is None:
                return None
            status = row["status"]
            if status in self.TERMINAL and action != "note":
                raise ValueError(f"alert already {status}; only notes allowed")
            if action in ("release", "confirm_fraud", "freeze"):
                status = {"release": "RELEASED", "confirm_fraud": "CONFIRMED_FRAUD",
                          "freeze": "FROZEN"}[action]
                self.db.execute(
                    "UPDATE alerts SET status=?, analyst_action=?, updated_ts=? WHERE id=?",
                    (status, action, self._now(), alert_id))
            elif action == "assign":
                self.db.execute(
                    "UPDATE alerts SET assignee=?, analyst_action=?, updated_ts=? WHERE id=?",
                    (assignee or actor, action, self._now(), alert_id))
            elif action == "escalate":
                sla = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
                self.db.execute(
                    "UPDATE alerts SET priority='P1', sla_due=?, escalations=escalations+1,"
                    " analyst_action=?, updated_ts=? WHERE id=?",
                    (sla, action, self._now(), alert_id))
            elif action == "note":
                if not note:
                    raise ValueError("note text required")
                self.db.execute(
                    "INSERT INTO alert_notes(alert_id,actor,note,ts) VALUES(?,?,?,?)",
                    (alert_id, actor, note, self._now()))
            else:
                raise ValueError(f"unknown action {action}")
            self.db.execute("INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                            (actor, action, f"alert:{alert_id}", status, self._now()))
            self.db.commit()
            return self.alert_detail(alert_id, tenant_id)

    def audit(self, limit: int = 50) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]

    def stats(self, tenant_id: str | None = None) -> dict:
        where = "WHERE tenant_id=?" if tenant_id else ""
        args = (tenant_id,) if tenant_id else ()
        row = self.db.execute(
            f"""SELECT COUNT(*) total,
                      SUM(decision='ALLOW') allowed,
                      SUM(decision='STEP_UP') step_up,
                      SUM(decision='HOLD') held,
                      SUM(decision='BLOCK') blocked,
                      COALESCE(SUM(CASE WHEN decision IN ('HOLD','BLOCK') THEN amount END),0) protected
               FROM decisions {where}""", args).fetchone()
        out = {k: (row[k] or 0) for k in row.keys()}
        awhere = " AND tenant_id=?" if tenant_id else ""
        out["open_alerts"] = self.db.execute(
            f"SELECT COUNT(*) FROM alerts WHERE status='OPEN'{awhere}", args).fetchone()[0]
        out["p1_alerts"] = self.db.execute(
            f"SELECT COUNT(*) FROM alerts WHERE status='OPEN' AND priority='P1'{awhere}", args).fetchone()[0]
        out["tenant_id"] = tenant_id or "all"
        return out

    def series(self, tenant_id: str | None = None) -> dict:
        """Chart data: score histogram, decision mix, top signals."""
        where = "WHERE tenant_id=?" if tenant_id else ""
        args = (tenant_id,) if tenant_id else ()
        hist = [0] * 10
        for (score,) in self.db.execute(f"SELECT score FROM decisions {where}", args):
            hist[min(9, (score or 0) // 10)] += 1
        signal_counts: dict[str, int] = {}
        for (raw,) in self.db.execute(f"SELECT signals_json FROM decisions {where}", args):
            for sig in json.loads(raw or "[]"):
                signal_counts[sig["rule"]] = signal_counts.get(sig["rule"], 0) + 1
        top = sorted(signal_counts.items(), key=lambda kv: -kv[1])[:8]
        return {"score_histogram": hist,
                "top_signals": [{"rule": r, "count": c} for r, c in top]}

    def recent_decisions(self, limit: int = 20,
                         tenant_id: str | None = None) -> list[dict]:
        if tenant_id:
            rows = self.db.execute(
                "SELECT * FROM decisions WHERE tenant_id=? ORDER BY id DESC LIMIT ?",
                (tenant_id, limit))
        else:
            rows = self.db.execute(
                "SELECT * FROM decisions ORDER BY id DESC LIMIT ?", (limit,))
        out = []
        for r in rows:
            d = dict(r)
            d["signals"] = json.loads(d.pop("signals_json") or "[]")
            out.append(d)
        return out


    # --- v0.3 webhook delivery log ---
    def record_webhook(self, event_type: str, result: dict) -> None:
        with self._lock:
            self.db.execute(
                "INSERT INTO webhook_deliveries(event_type,delivered,status,signed,error,ts)"
                " VALUES(?,?,?,?,?,?)",
                (event_type, 1 if result.get("delivered") else 0,
                 result.get("status"), 1 if result.get("signed") else 0,
                 result.get("error") or result.get("reason"), self._now()))
            self.db.commit()

    def webhook_deliveries(self, limit: int = 20) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM webhook_deliveries ORDER BY id DESC LIMIT ?", (limit,))]


    # --- v0.4 Phase 2 Upgrade: cases, threat intel, feedback weights ---
    def create_case(self, title: str, account_id: str | None = None,
                    priority: str = "P2", assignee: str | None = None,
                    summary: str | None = None,
                    alert_ids: list[int] | None = None,
                    actor: str = "analyst",
                    tenant_id: str = "default-bank") -> dict:
        with self._lock:
            cur = self.db.execute(
                "INSERT INTO cases(title,priority,assignee,account_id,summary,created_ts,updated_ts,tenant_id)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (title, priority, assignee, account_id, summary,
                 self._now(), self._now(), tenant_id))
            case_id = cur.lastrowid
            linked = self._link_alerts(case_id, alert_ids or [])
            self.db.execute(
                "INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                (actor, "case_create", f"case:{case_id}", title, self._now()))
            self.db.commit()
            case = self.case_detail(case_id, tenant_id)
            case["linked_alerts"] = linked
            return case

    def _link_alerts(self, case_id: int, alert_ids: list[int]) -> int:
        linked = 0
        for alert_id in alert_ids:
            if self.db.execute("SELECT 1 FROM alerts WHERE id=?",
                               (alert_id,)).fetchone():
                cur = self.db.execute(
                    "INSERT OR IGNORE INTO case_alerts(case_id,alert_id) VALUES(?,?)",
                    (case_id, alert_id))
                linked += cur.rowcount
        return linked

    def link_alert_to_case(self, case_id: int, alert_id: int,
                           actor: str = "analyst") -> dict | None:
        with self._lock:
            if not self.db.execute("SELECT 1 FROM cases WHERE id=?",
                                   (case_id,)).fetchone():
                return None
            if not self.db.execute("SELECT 1 FROM alerts WHERE id=?",
                                   (alert_id,)).fetchone():
                raise ValueError("alert not found")
            self._link_alerts(case_id, [alert_id])
            self.db.execute(
                "UPDATE cases SET updated_ts=? WHERE id=?", (self._now(), case_id))
            self.db.execute(
                "INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                (actor, "case_link_alert", f"case:{case_id}",
                 f"alert:{alert_id}", self._now()))
            self.db.commit()
            return self.case_detail(case_id)

    def cases(self, status: str | None = None,
              tenant_id: str | None = None) -> list[dict]:
        q = ("SELECT c.*, COUNT(ca.alert_id) AS alert_count FROM cases c "
             "LEFT JOIN case_alerts ca ON ca.case_id=c.id WHERE 1=1")
        args_list: list = []
        if status:
            q += " AND c.status=?"; args_list.append(status)
        if tenant_id:
            q += " AND c.tenant_id=?"; args_list.append(tenant_id)
        args = tuple(args_list)
        q += " GROUP BY c.id ORDER BY c.id DESC LIMIT 100"
        return [dict(r) for r in self.db.execute(q, args)]

    def case_detail(self, case_id: int,
                    tenant_id: str | None = None) -> dict | None:
        if tenant_id:
            row = self.db.execute(
                "SELECT * FROM cases WHERE id=? AND tenant_id=?",
                (case_id, tenant_id)).fetchone()
        else:
            row = self.db.execute("SELECT * FROM cases WHERE id=?",
                                  (case_id,)).fetchone()
        if row is None:
            return None
        case = dict(row)
        case["alerts"] = [dict(r) for r in self.db.execute(
            "SELECT a.* FROM alerts a JOIN case_alerts ca ON ca.alert_id=a.id "
            "WHERE ca.case_id=? ORDER BY a.id", (case_id,))]
        case["alert_count"] = len(case["alerts"])
        return case

    def case_action(self, case_id: int, action: str, actor: str = "analyst",
                    assignee: str | None = None,
                    summary: str | None = None) -> dict | None:
        with self._lock:
            row = self.db.execute("SELECT * FROM cases WHERE id=?",
                                  (case_id,)).fetchone()
            if row is None:
                return None
            if action == "close":
                self.db.execute(
                    "UPDATE cases SET status='CLOSED', updated_ts=? WHERE id=?",
                    (self._now(), case_id))
            elif action == "reopen":
                self.db.execute(
                    "UPDATE cases SET status='OPEN', updated_ts=? WHERE id=?",
                    (self._now(), case_id))
            elif action == "assign":
                self.db.execute(
                    "UPDATE cases SET assignee=?, updated_ts=? WHERE id=?",
                    (assignee or actor, self._now(), case_id))
            elif action == "escalate":
                self.db.execute(
                    "UPDATE cases SET priority='P1', updated_ts=? WHERE id=?",
                    (self._now(), case_id))
            elif action == "note":
                if not summary:
                    raise ValueError("summary/note text required")
                self.db.execute(
                    "UPDATE cases SET summary=?, updated_ts=? WHERE id=?",
                    (summary, self._now(), case_id))
            else:
                raise ValueError(f"unknown case action {action}")
            self.db.execute(
                "INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                (actor, f"case_{action}", f"case:{case_id}", "", self._now()))
            self.db.commit()
            return self.case_detail(case_id)

    def import_threat_intel(self, entries: list[dict],
                            actor: str = "analyst") -> int:
        with self._lock:
            added = 0
            for e in entries:
                cur = self.db.execute(
                    "INSERT OR IGNORE INTO threat_intel_entries(network,source,ts)"
                    " VALUES(?,?,?)",
                    (e["network"], e.get("source", "local-file"), self._now()))
                added += cur.rowcount
            self.db.execute(
                "INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                (actor, "threat_intel_import", "threat_intel",
                 f"{added} new entries", self._now()))
            self.db.commit()
            return added

    def threat_intel_entries(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT network,source,ts FROM threat_intel_entries ORDER BY id")]

    # Feedback loop: bounded +-5 adjustment per signal, fully audited.
    MAX_ADJUSTMENT = 5

    def signal_adjustments(self) -> dict[str, int]:
        return {r["rule"]: r["adjustment"] for r in self.db.execute(
            "SELECT rule,adjustment FROM signal_weights")}

    def apply_feedback(self, alert_id: int, action: str,
                       actor: str = "analyst") -> list[dict]:
        """confirm_fraud/freeze => +1 to the alert's signals;
        release => -1. Bounded, audited, never silent."""
        if action not in ("confirm_fraud", "freeze", "release"):
            return []
        delta = -1 if action == "release" else 1
        with self._lock:
            alert = self.db.execute(
                "SELECT transaction_id FROM alerts WHERE id=?",
                (alert_id,)).fetchone()
            if alert is None:
                return []
            decision = self.db.execute(
                "SELECT signals_json FROM decisions WHERE transaction_id=? "
                "ORDER BY id DESC LIMIT 1",
                (alert["transaction_id"],)).fetchone()
            if decision is None:
                return []
            changes = []
            for sig in json.loads(decision["signals_json"] or "[]"):
                rule = sig["rule"]
                row = self.db.execute(
                    "SELECT adjustment FROM signal_weights WHERE rule=?",
                    (rule,)).fetchone()
                old = row["adjustment"] if row else 0
                new = max(-self.MAX_ADJUSTMENT,
                          min(self.MAX_ADJUSTMENT, old + delta))
                self.db.execute(
                    "INSERT INTO signal_weights(rule,adjustment,confirmations,releases,updated_ts)"
                    " VALUES(?,?,?,?,?) ON CONFLICT(rule) DO UPDATE SET"
                    " adjustment=excluded.adjustment,"
                    " confirmations=confirmations+excluded.confirmations,"
                    " releases=releases+excluded.releases,"
                    " updated_ts=excluded.updated_ts",
                    (rule, new, 1 if delta > 0 else 0,
                     1 if delta < 0 else 0, self._now()))
                self.db.execute(
                    "INSERT INTO feedback_log(alert_id,action,rule,old_adjustment,"
                    "new_adjustment,actor,ts) VALUES(?,?,?,?,?,?,?)",
                    (alert_id, action, rule, old, new, actor, self._now()))
                changes.append({"rule": rule, "old": old, "new": new})
            self.db.execute(
                "INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                (actor, "feedback_apply", f"alert:{alert_id}",
                 f"{action}: {len(changes)} signals adjusted", self._now()))
            self.db.commit()
            return changes

    def feedback_weights(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT rule,adjustment,confirmations,releases,updated_ts "
            "FROM signal_weights ORDER BY rule")]

    def reset_feedback(self, actor: str = "admin") -> int:
        with self._lock:
            cur = self.db.execute("DELETE FROM signal_weights")
            self.db.execute(
                "INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                (actor, "feedback_reset", "signal_weights",
                 f"{cur.rowcount} rules reset", self._now()))
            self.db.commit()
            return cur.rowcount


    def tenants(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT tenant_id, COUNT(*) decisions FROM decisions "
            "GROUP BY tenant_id ORDER BY tenant_id")
        return [dict(r) for r in rows]
