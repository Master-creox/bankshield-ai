# Phase 5 Upgrade Level 4 (v1.7.0)

Defensive bank fraud firewall **prototype, synthetic data only**.
Not production banking software. No real streaming platform, bank
system, customer, or ML training/serving data is used.

## Stream windowing / aggregation simulation

Event-time windows over synthetic transaction events
(`app/phase5_level4.py`, `WindowStream` + `window_aggregate`):

- **Tumbling** — fixed non-overlapping windows per key.
- **Hopping** — fixed windows advancing by a hop (overlap allowed;
  hop must be ≤ window size).
- **Session** — per-key sessions split on inactivity gaps.
- **Watermark + allowed lateness** — events earlier than
  `watermark - allowed_lateness` are late: counted and reported with
  their keys, never silently merged into a closed window.
- Aggregates per window/key: count, amount sum/avg/max, risk avg/max,
  blocked/held/allowed counts, channel mix. SHA-256 checksum.
- Bounded ingest buffer (capacity rejections counted, never silent).

Endpoints: `GET /api/v1/stream/windows/status`,
`POST /api/v1/stream/windows/ingest`,
`POST /api/v1/stream/windows/aggregate`,
`POST /api/v1/stream/windows/simulate`.

## Fraud-ring risk forecasting

`GET /api/v1/graph/fraud-rings/forecast?windows=4&horizon=2` —
least-squares linear-trend extrapolation of each tracked ring's size,
internal amount and risk score over the Level 3 evolution history,
with fit R² and a plain confidence label (low/medium/high; a single
history point carries forward, no invented trend). Risk forecasts are
clamped to 0–100. Growing high-risk rings are flagged for priority
review. This is an analyst planning aid over synthetic history —
not proof, and not a prediction about real people.

## Model monitoring dashboard data

`GET /api/v1/models/monitoring?points=24` — seeded synthetic
monitoring series per champion model, anchored on registered
metrics: precision/recall/F1 drift, latency p50/p95, throughput,
error rate, and feature-distribution PSI (population stability
index) with stable/moderate/major bands. Threshold breaches
(F1 drop ≥ 0.05, PSI ≥ 0.25, error rate ≥ 1%) raise monitoring
alerts for analyst review. Nothing auto-retrains or auto-promotes.
Prototype decision traffic for the tenant is reported separately and
labelled as synthetic.

## Incident timeline reconstruction

`GET /api/v1/incident/timeline?account_id=&case_id=&format=json|markdown`
— merges this prototype's synthetic decisions, alerts (with notes and
updates), cases and audit entries for one tenant (optionally one
account or one case) into a single chronological timeline, classified
into detection / escalation / containment / resolution / activity
phases, with inter-event gaps, duration, phase counts, Markdown
export and a SHA-256 checksum. Tenant isolation is strict. Analyst
review aid, not proof of fraud.

## Honest scope

Additive `/api/v1` endpoints only (API freeze kept). Package metadata
final; **not published to PyPI** — pending owner account/approval.
