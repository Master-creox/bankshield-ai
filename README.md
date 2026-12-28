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
| **ML anomaly (v0.2)** | Pure-stdlib isolation forest vs account baseline, capped assist signal with unusual-feature explanation |
| **Mule graph (v0.2)** | Fan-in/fan-out, forwarding chains, rapid pass-through, shared device/IP infrastructure |
| **Behaviour profiles (v0.2)** | Baselines learned only from ALLOWed transactions (attack cannot poison them quickly) |
| **Live feed (Phase 2)** | SSE event stream: scores, alert actions, demo runs in real time |
| **Velocity counters (Phase 2)** | Persistent account/payee/IP windows, SQLite default, Redis-ready |
| **Signed webhooks (Phase 2)** | HMAC-SHA256 alert notifications, env-configured, delivery log |
| **Incident export (Phase 2)** | JSON + Markdown draft report for analyst review |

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

Dashboard, demo-result, AI-attack scenarios and test-result screenshots
are shared with the release notes. Run the demo and open the dashboard
locally to see the live black-gold SOC view with score-distribution and
top-signal charts (auto-refresh, no external assets).

## Quickstart

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
# Dashboard: http://localhost:8000/   API docs: http://localhost:8000/docs
```

Run tests (42 tests):

```bash
.venv/bin/python -m pytest -q
```

Docker:

```bash
BANKSHIELD_API_KEY=<your-own-key> docker compose up --build
# Dashboard: http://localhost:8000/
```

Deploy on Render: `render.yaml` is included (health check
`/api/v1/health`); set `BANKSHIELD_API_KEY`, `BANKSHIELD_WEBHOOK_URL`
and `BANKSHIELD_WEBHOOK_SECRET` in the Render dashboard — secrets are
never committed. Note: SQLite on the free tier is ephemeral.

Admin endpoints (alerts, demo, scenarios, audit) require header
`X-API-Key` when `BANKSHIELD_API_KEY` is set — never hardcode or share
the key. Unset = local demo mode, and `/api/v1/health` reports
`admin_auth_enabled: false` honestly. Every endpoint is rate-limited
per IP (`BANKSHIELD_RATE_LIMIT_PER_MIN`, default 300).

## API

```
GET  /                              SOC dashboard (black-gold)
GET  /api/v1/health
POST /api/v1/events/login           score a login attempt
POST /api/v1/transactions/score     score + decision, with reasons
POST /api/v1/beneficiaries/check    new-payee cooling / mule check
POST /api/v1/maker-checker/verify   approval-pair integrity check
GET  /api/v1/alerts                 SOC alert queue (admin)
GET  /api/v1/alerts/{id}            alert detail + notes + SLA (admin)
POST /api/v1/alerts/{id}/action     release/confirm_fraud/freeze/assign/escalate/note (admin)
GET  /api/v1/accounts/{id}/risk     learned behaviour profile + recent decisions
GET  /api/v1/graph/mule-suspects    mule-graph suspects with reasons
GET  /api/v1/graph/summary          graph size + suspect count
GET  /api/v1/stats/series           chart data (histogram, top signals)
GET  /api/v1/audit                  analyst audit log (admin)
POST /api/v1/demo/run               1,113-transaction simulation (admin)
GET  /api/v1/scenarios              list AI-attack scenarios
POST /api/v1/scenarios/run          run all scenarios (admin)
POST /api/v1/scenarios/{name}/run   credential_stuffing / deepfake_approval /
                                    prompt_injection / adaptive_fraud / mule_network
GET  /api/v1/events/stream          SSE live feed (?once=1 = snapshot)
GET  /api/v1/events/history         buffered recent events
GET  /api/v1/velocity/{account}     persistent velocity counters
GET  /api/v1/webhooks/status        webhook config + delivery log (admin)
POST /api/v1/webhooks/test          send signed test webhook (admin)
GET  /api/v1/incident/report.json   incident report draft (admin)
GET  /api/v1/incident/report.md     incident report Markdown (admin)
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

FastAPI core → explainable rule engine + pure-stdlib isolation-forest
anomaly assist (capped, explained, never the sole blocker) + mule-graph
analysis + persistent velocity counters (SQLite, Redis-ready interface)
+ SSE event bus + signed webhooks → black-gold SOC dashboard with charts,
live feed and wired analyst actions. Decisions/alerts/audit/webhook log
in SQLite. API-key admin auth + per-IP rate limiting. Docker + Render
config included.

## Roadmap

- [x] Phase 1 (v0.1.0) — Core engine: login + transaction scoring, decisions, dashboard, tests
- [x] v0.2.0 — Isolation-forest anomaly assist, mule graph, learned behaviour
      profiles, alert workflow (assign/escalate/notes/SLA), admin API-key auth,
      rate limiting, Docker, charts dashboard, 5 AI-attack scenarios, 28 tests
- [x] Phase 2 (v0.3.0) — SSE live feed, persistent velocity counters
      (Redis-ready), signed webhooks, dashboard analyst actions, incident
      export, Render config, 42 tests
- [ ] Phase 3 — Analyst case view, beneficiary cooling workflows
- [ ] Phase 4 — Gradient-boosting assist on synthetic labelled data
- [ ] Phase 5 — Live demo deploy verification + hardening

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
