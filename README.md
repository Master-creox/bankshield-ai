# BankShield AI — Real-Time Bank Fraud Firewall

**Paisa jaane se pehle transaction roko.** A defensive prototype that scores
bank logins and transactions in real time, explains every score, and responds
— allow, step-up, hold, or block — before money leaves.

> ⚠️ **Honest status:** This is a **prototype built on synthetic data only**.
> No real bank system is connected, scanned, or touched. It demonstrates the
> defence pattern end-to-end; it is not production banking software and makes
> no compliance claims.

## Why

In December 2026, Indian banks reported back-to-back cyber incidents:
compromised customer credentials, automated bot traffic flooding internet
banking, suspicious cloud activity, and — in the largest disclosed case —
about **₹92.54 crore moved through 1,113 unauthorised transactions**, with
questions raised about maker-checker and OTP controls.

The lesson: attackers often don't break the wall — they **log in like a real
user, approve like a real officer, and transfer like a real customer**, only
faster, in bulk, and to mule accounts. The fraud is visible in *behaviour*.
BankShield AI watches that behaviour.

## What it detects

| Layer | Signals |
|---|---|
| **Login & device** | New device, foreign login, impossible travel, failed-login bursts, OTP fatigue |
| **AI-bot attacks** | Credential stuffing (one IP, many accounts), bot/API request rate, headless-browser fingerprint |
| **Transaction** | Velocity (count + amount), amount anomaly vs account baseline, new-beneficiary-immediate-large, structuring (just-below-threshold splitting), dormant-account wake-up, time anomaly |
| **Maker-checker integrity** | Same device/IP for maker + checker → **auto-hold**, instant approvals |
| **Adaptive AI fraud** | Many payees + varying amounts in minutes, mule fan-in graph |
| **AI-attack flags** | Deepfake-approval suspicion → auto-hold + call-back, prompt-injection attempts |

## Response engine

| Score | Decision |
|---|---|
| 0–39 | ✅ Allow |
| 40–64 | 🔐 Step-up (extra OTP / biometric / call-back) |
| 65–84 | ⏸️ Hold for analyst review |
| 85–100 | 🛑 Block + SOC alert |

Every decision returns the exact signals that fired — **explainable first,
no black-box blocks**.

## Demo: the 1,113-transaction replay

```bash
python demo.py
```

Replays the December-2026 pattern on synthetic data: compromised session →
fresh beneficiaries → maker+checker on the same device → 1,113 rapid split
transfers. Current result: **detection at transaction #1** (same-device
maker-checker is a critical signal), **100% of the attempted ₹83.57 crore
(synthetic) held/blocked**, and 0 blocks on normal vendor traffic.

## Screenshots

Dashboard, demo-result and test-result screenshots are shared with the
v0.1.0 release notes. Run the demo and open the dashboard locally to see
the live black-gold SOC view.

## Quickstart

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
# Dashboard: http://localhost:8000/   API docs: http://localhost:8000/docs
```

Run tests:

```bash
.venv/bin/python -m pytest -q
```

## API

```
GET  /                              SOC dashboard (black-gold)
GET  /api/v1/health
POST /api/v1/events/login           score a login attempt
POST /api/v1/transactions/score     score + decision, with reasons
POST /api/v1/beneficiaries/check    new-payee cooling / mule check
POST /api/v1/maker-checker/verify   approval-pair integrity check
GET  /api/v1/alerts                 SOC alert queue
POST /api/v1/alerts/{id}/action     release / confirm_fraud / freeze
GET  /api/v1/accounts/{id}/risk     account profile + recent decisions
GET  /api/v1/graph/mule-suspects    mule fan-in suspects
POST /api/v1/demo/run               1,113-transaction simulation
```

Example response:

```json
{
  "transaction_id": "ATK-0001",
  "score": 100,
  "decision": "BLOCK",
  "signals": [
    {"rule": "maker_checker_same_device", "weight": 35,
     "detail": "Maker and checker approved from the same device fingerprint"},
    {"rule": "new_beneficiary_immediate_large", "weight": 20,
     "detail": "Payee added 3 minutes ago, first transfer Rs.835,243"}
  ]
}
```

## Architecture

FastAPI core → explainable rule engine (velocity counters in memory,
decisions/alerts/audit in SQLite) → black-gold SOC dashboard. Rules first;
ML (Isolation Forest / gradient boosting) is planned as an *assist* signal,
never the sole blocker. Full design: see the project blueprint.

## Roadmap

- [x] Phase 1 — Core engine: login + transaction scoring, decisions, dashboard, tests
- [ ] Phase 2 — Beneficiary cooling workflows, Redis velocity, analyst case view
- [ ] Phase 3 — Mule graph visualisation, bot-guard edge middleware
- [ ] Phase 4 — ML assist signal on synthetic labelled data
- [ ] Phase 5 — Live demo deploy + incident-report draft export

## Limitations (honest list)

- Synthetic data ≠ real fraud. Real attackers adapt; real bank data is noisier.
- AI-attack flags (deepfake, prompt injection) are *inputs* in this prototype —
  a real deployment needs detector services feeding them.
- False positives hurt real customers, hence hold/step-up before block.
- No real bank integration is attempted without authorisation.

## Author

**Akash Kumar** — BCA Cybersecurity, JAIN College.
Mission: *"Hume India hi nahi, Indians ko bhi protection dena hai."*

If you are a customer and see a transaction you didn't make: call your bank
immediately and report on the national helpline **1930** / cybercrime.gov.in.

## License

MIT — see [LICENSE](LICENSE). Defensive use only — see [SECURITY.md](SECURITY.md).
