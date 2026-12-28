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
        self.db.commit()

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def save_decision(self, txn_id: str, account_id: str, amount: float,
                      score: int, decision: str, signals: list) -> None:
        with self._lock:
            self.db.execute(
                "INSERT INTO decisions(transaction_id,account_id,amount,score,decision,signals_json,ts)"
                " VALUES(?,?,?,?,?,?,?)",
                (txn_id, account_id, amount, score, decision, json.dumps(signals), self._now()))
            if decision in ("HOLD", "BLOCK"):
                severity = "CRITICAL" if decision == "BLOCK" else "HIGH"
                sla = (datetime.now(timezone.utc)
                       + timedelta(minutes=15 if severity == "CRITICAL" else 60)).isoformat()
                self.db.execute(
                    "INSERT INTO alerts(type,severity,account_id,transaction_id,ts,priority,sla_due,updated_ts)"
                    " VALUES(?,?,?,?,?,?,?,?)",
                    ("TRANSACTION_RISK", severity, account_id, txn_id, self._now(),
                     "P1" if severity == "CRITICAL" else "P2", sla, self._now()))
            self.db.commit()

    def alerts(self, status: str | None = None) -> list[dict]:
        q = "SELECT * FROM alerts"
        args: tuple = ()
        if status:
            q += " WHERE status=?"
            args = (status,)
        q += " ORDER BY id DESC LIMIT 100"
        return [dict(r) for r in self.db.execute(q, args)]

    TERMINAL = {"RELEASED", "CONFIRMED_FRAUD", "FROZEN"}

    def alert_detail(self, alert_id: int) -> dict | None:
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
                     assignee: str | None = None, note: str | None = None) -> dict | None:
        """Workflow: release/confirm_fraud/freeze (terminal), assign,
        escalate (priority up + SLA halved), note. Terminal alerts only
        accept notes — no silent re-opening."""
        with self._lock:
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
            return self.alert_detail(alert_id)

    def audit(self, limit: int = 50) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]

    def stats(self) -> dict:
        row = self.db.execute(
            """SELECT COUNT(*) total,
                      SUM(decision='ALLOW') allowed,
                      SUM(decision='STEP_UP') step_up,
                      SUM(decision='HOLD') held,
                      SUM(decision='BLOCK') blocked,
                      COALESCE(SUM(CASE WHEN decision IN ('HOLD','BLOCK') THEN amount END),0) protected
               FROM decisions""").fetchone()
        out = {k: (row[k] or 0) for k in row.keys()}
        out["open_alerts"] = self.db.execute(
            "SELECT COUNT(*) FROM alerts WHERE status='OPEN'").fetchone()[0]
        out["p1_alerts"] = self.db.execute(
            "SELECT COUNT(*) FROM alerts WHERE status='OPEN' AND priority='P1'").fetchone()[0]
        return out

    def series(self) -> dict:
        """Chart data: score histogram, decision mix, top signals."""
        hist = [0] * 10
        for (score,) in self.db.execute("SELECT score FROM decisions"):
            hist[min(9, (score or 0) // 10)] += 1
        signal_counts: dict[str, int] = {}
        for (raw,) in self.db.execute("SELECT signals_json FROM decisions"):
            for sig in json.loads(raw or "[]"):
                signal_counts[sig["rule"]] = signal_counts.get(sig["rule"], 0) + 1
        top = sorted(signal_counts.items(), key=lambda kv: -kv[1])[:8]
        return {"score_histogram": hist,
                "top_signals": [{"rule": r, "count": c} for r, c in top]}

    def recent_decisions(self, limit: int = 20) -> list[dict]:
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
