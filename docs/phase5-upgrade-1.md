# Phase 5 Upgrade 1 (v1.4.0)

Defensive bank fraud firewall **prototype, synthetic data only**.
Not production banking software. No real Kafka/streaming platform, bank
system, customer, or ML training data is used, and nothing here is proof
of fraud — every output is an analyst review signal.

## Stream backpressure + dead-letter simulation

A bounded in-process queue (`app/phase5_upgrade.py: BackpressureStream`)
shows what happens when a producer bursts faster than the consumer:

- **Pressure levels** — queue utilization → `normal` / `elevated`
  (≥60%) / `critical` (≥90%), with plain advice for each level.
- **Policies** — `reject` (default: producer is told "queue full, retry
  later"; records are never silently dropped) or `drop_oldest`
  (oldest queued record dropped, always counted in metrics).
- **Poison records** — payload flagged `poison`, missing `amount`, or
  non-numeric `amount` fail processing, retry up to `max_attempts`
  (default 3), then park in the **dead-letter queue** with the failure
  reason. An analyst can inspect and **replay** them, optionally with
  the schema fixed first. Replay is audited.
- **Simulation** — burst publish vs slower consumer ticks, peak
  pressure, accepted/rejected counts, drain ticks, DLQ total.

Endpoints:

- `GET /api/v1/stream/backpressure/status`
- `POST /api/v1/stream/backpressure/publish` (analyst)
- `POST /api/v1/stream/backpressure/process` (analyst)
- `POST /api/v1/stream/backpressure/simulate` (analyst)
- `GET /api/v1/stream/dead-letter`
- `POST /api/v1/stream/dead-letter/replay` (analyst, audited)

## Fraud ring visualization data

`GET /api/v1/graph/fraud-rings/visualization` returns SVG/canvas-ready
**nodes and edges** for the Phase 5 fraud rings: deterministic circular
layout per ring (same input → same coordinates), node size by suspect
risk, and typed edges — `transfer` (money moved), `shared_device`,
`shared_ip` — with a legend and canvas size. A ring is a review signal,
not proof.

## Model A/B test simulation

`POST /api/v1/models/{name}/ab-test` (analyst) simulates champion vs
challenger on synthetic outcomes generated from the registry metrics:

- Stable hash bucketing — the same synthetic account always lands in
  the same variant; `challenger_traffic` controls the split.
- Per-variant precision / recall / F1 / false-positive rate, delta F1,
  and a recommendation. Small samples return **inconclusive** instead
  of a fake winner.
- `auto_promoted` is always `false`: no real traffic is split, no
  customer is affected, and promotion always needs analyst approval.

## Alert correlation engine

`GET /api/v1/alerts/correlation?window_minutes=60` groups related
alerts so the SOC sees incidents, not rows:

- **Same-account clusters** — repeated alerts on one account (possible
  takeover/mule pattern), with types, severities, time span,
  correlation score, hypothesis, and a dedupe suggestion
  ("N alerts → 1 case").
- **Type-burst clusters** — same alert type across ≥3 accounts inside
  the window (possible coordinated wave, e.g. credential stuffing).
- Uncorrelated alerts are counted honestly; grouping is a triage aid,
  not proof of a coordinated attack.

## Honest scope

Synthetic data only, in-process simulation, additive `/api/v1`
endpoints (API freeze kept). Package metadata is final but the package
is **not published to PyPI** — that stays pending the owner's account
and approval.
