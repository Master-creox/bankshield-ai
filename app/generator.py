"""Synthetic data generator + the 1,113-transaction demo scenario.

All accounts, devices, IPs and amounts are generated. No real bank,
customer or transaction data is used anywhere.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from .engine import AccountProfile, RiskEngine, TxnEvent

CORP_ACCOUNT = "CORP-SYNTH-001"


def corporate_profile() -> AccountProfile:
    return AccountProfile(
        account_id=CORP_ACCOUNT, account_type="corporate",
        median_amount=250_000, daily_amount_norm=2_100_000,
        usual_hour_start=9, usual_hour_end=19,
        known_devices={"device-maker-01", "device-checker-01"},
        known_beneficiaries={f"VENDOR-{i:02d}" for i in range(1, 9)},
    )


def retail_profile(account_id: str = "RETAIL-SYNTH-001") -> AccountProfile:
    return AccountProfile(
        account_id=account_id, account_type="retail",
        median_amount=2_000, daily_amount_norm=50_000,
        usual_hour_start=7, usual_hour_end=23,
        known_devices={"device-retail-01"},
        known_beneficiaries={"FAMILY-01", "RENT-01"},
    )


def normal_transactions(n: int = 40, seed: int = 7) -> list[TxnEvent]:
    """Ordinary corporate vendor payments — should mostly ALLOW."""
    rng = random.Random(seed)
    base = datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc)
    txns = []
    for i in range(n):
        txns.append(TxnEvent(
            transaction_id=f"NORM-{i+1:04d}", from_account=CORP_ACCOUNT,
            to_account=f"VENDOR-{rng.randint(1, 8):02d}",
            amount=rng.choice([120_000, 180_000, 250_000, 310_000]),
            ts=base + timedelta(minutes=25 * i),
            device_id="device-maker-01", ip="203.0.113.10",
            maker_id="maker-01", checker_id="checker-01",
            maker_device="device-maker-01", checker_device="device-checker-01",
            maker_ip="203.0.113.10", checker_ip="203.0.113.11",
            approval_seconds=rng.randint(300, 3600),
        ))
    return txns


def attack_transactions(n: int = 1113, seed: int = 42) -> list[TxnEvent]:
    """Replay of the Dec-2026 pattern on synthetic data.

    Compromised credentials -> new device/foreign session -> 12 fresh
    beneficiaries -> maker+checker on the SAME device -> rapid split
    transfers to many payees (total ~Rs.92 crore scale).
    """
    rng = random.Random(seed)
    base = datetime(2026, 12, 29, 2, 14, tzinfo=timezone.utc)  # 2 AM IST-ish odd hour UTC demo
    payees = [f"MULE-SYNTH-{i:02d}" for i in range(1, 58)]
    txns = []
    for i in range(n):
        txns.append(TxnEvent(
            transaction_id=f"ATK-{i+1:04d}", from_account=CORP_ACCOUNT,
            to_account=payees[i % len(payees)],
            amount=rng.randint(500_000, 990_000),
            ts=base + timedelta(seconds=20 * i),
            device_id="device-attacker-99", ip="198.51.100.77",
            beneficiary_added_minutes_ago=rng.randint(2, 9),
            maker_id="maker-01", checker_id="checker-01",
            maker_device="device-attacker-99", checker_device="device-attacker-99",
            maker_ip="198.51.100.77", checker_ip="198.51.100.77",
            approval_seconds=rng.randint(3, 20),
            session_risk=25,  # new device + foreign login + stuffing burst
            api_requests_per_minute=rng.randint(90, 180),
        ))
    return txns


def run_demo(engine: RiskEngine | None = None) -> dict:
    """Score normal traffic, then the attack. Return the result card."""
    engine = engine or RiskEngine()
    profile = corporate_profile()

    normal_results = [engine.score_transaction(t, profile) for t in normal_transactions()]
    normal_blocked = sum(1 for r in normal_results if r["decision"] == "BLOCK")
    normal_held = sum(1 for r in normal_results if r["decision"] == "HOLD")

    attack = attack_transactions()
    counts = {"ALLOW": 0, "STEP_UP": 0, "HOLD": 0, "BLOCK": 0}
    attempted = protected = 0.0
    detection_point = None
    first_signals: list = []
    for idx, txn in enumerate(attack, start=1):
        result = engine.score_transaction(txn, profile)
        counts[result["decision"]] += 1
        attempted += txn.amount
        if result["decision"] in ("HOLD", "BLOCK"):
            protected += txn.amount
            if detection_point is None:
                detection_point = idx
                first_signals = result["signals"]
    return {
        "scenario": "1113-transaction synthetic attack replay",
        "attempted_transactions": len(attack),
        "attempted_amount_inr": round(attempted),
        "protected_amount_inr": round(protected),
        "protected_percent": round(100 * protected / attempted, 2) if attempted else 0,
        "detection_at_transaction": detection_point,
        "decisions": counts,
        "first_detection_signals": first_signals,
        "normal_traffic": {"scored": len(normal_results), "held": normal_held,
                           "blocked": normal_blocked},
        "data": "synthetic only — no real bank or customer data",
    }
