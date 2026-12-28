"""SQLite persistence for decisions, alerts and audit (stdlib only)."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone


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
            """
        )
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
                self.db.execute(
                    "INSERT INTO alerts(type,severity,account_id,transaction_id,ts) VALUES(?,?,?,?,?)",
                    ("TRANSACTION_RISK", "CRITICAL" if decision == "BLOCK" else "HIGH",
                     account_id, txn_id, self._now()))
            self.db.commit()

    def alerts(self, status: str | None = None) -> list[dict]:
        q = "SELECT * FROM alerts"
        args: tuple = ()
        if status:
            q += " WHERE status=?"
            args = (status,)
        q += " ORDER BY id DESC LIMIT 100"
        return [dict(r) for r in self.db.execute(q, args)]

    def alert_action(self, alert_id: int, action: str, actor: str = "analyst") -> dict | None:
        with self._lock:
            row = self.db.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone()
            if row is None:
                return None
            status = {"release": "RELEASED", "confirm_fraud": "CONFIRMED_FRAUD",
                      "freeze": "FROZEN"}.get(action, "OPEN")
            self.db.execute("UPDATE alerts SET status=?, analyst_action=? WHERE id=?",
                            (status, action, alert_id))
            self.db.execute("INSERT INTO audit_log(actor,action,entity,detail,ts) VALUES(?,?,?,?,?)",
                            (actor, action, f"alert:{alert_id}", status, self._now()))
            self.db.commit()
            return dict(self.db.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone())

    def stats(self) -> dict:
        row = self.db.execute(
            """SELECT COUNT(*) total,
                      SUM(decision='ALLOW') allowed,
                      SUM(decision='STEP_UP') step_up,
                      SUM(decision='HOLD') held,
                      SUM(decision='BLOCK') blocked,
                      COALESCE(SUM(CASE WHEN decision IN ('HOLD','BLOCK') THEN amount END),0) protected
               FROM decisions""").fetchone()
        return {k: (row[k] or 0) for k in row.keys()}

    def recent_decisions(self, limit: int = 20) -> list[dict]:
        rows = self.db.execute(
            "SELECT * FROM decisions ORDER BY id DESC LIMIT ?", (limit,))
        out = []
        for r in rows:
            d = dict(r)
            d["signals"] = json.loads(d.pop("signals_json") or "[]")
            out.append(d)
        return out
