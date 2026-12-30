# Phase 5 Upgrade Level 2 (v1.5.0)

Defensive prototype, **synthetic data only**. Not production banking
software. No real Kafka/streaming platform, bank system, customer, or ML
training data is used. Every feature below is a transparent simulation
or analyst review aid — never proof of fraud.

## Stream exactly-once simulation
`GET /api/v1/stream/exactly-once/status`,
`POST /api/v1/stream/exactly-once/publish|process|simulate`

Simulates the two halves of exactly-once streaming in-process:
- **Idempotent producer** — each record carries `(producer_id, sequence)`;
  a retry of an already-stored sequence is suppressed and counted.
- **Consumer dedupe ledger** — applied record IDs are remembered, so a
  crash/replay re-delivery (`redeliver=true`) applies nothing twice.

`simulate` publishes unique records with producer retries, processes,
then replays from the start and reports `exactly_once_holds`. Duplicates
are always counted, never silently swallowed. This is not a real
Kafka transaction — it demonstrates the semantics honestly.

## Fraud-ring case linking
`GET /api/v1/graph/fraud-rings/case-links` (dry-run plan),
`POST /api/v1/graph/fraud-rings/case-links` (apply, analyst)

Each detected fraud ring maps to one SOC case titled
`Fraud ring RING-n (<members>)`, with matching open alerts (member
accounts) linked. The plan shows create vs already-linked per ring;
applying is **idempotent** — re-running creates no duplicate cases.
Priority is P1 when ring risk is 85+, else P2. Tenant-scoped.

## SHAP-like explainability simulation
`POST /api/v1/models/{name}/explain` with `{"features": {...}}`

Additive feature contributions with transparent simulation weights:
`baseline + sum(contributions) = score` (additivity, the property real
SHAP values guarantee). Features are normalised 0..1; unknown features
are rejected with 422 so explanations never invent signals. Returns a
waterfall-sorted contribution list, decision band, and plain-language
top drivers. **Not** a real SHAP explainer or trained model.

## Analyst SLA escalation engine
`GET /api/v1/analyst/sla-escalations` (dry-run plan),
`POST /api/v1/analyst/sla-escalations/run` (apply, analyst)

Ladder: analyst (breached) → SOC lead (30+ min overdue) → duty manager
(120+ min overdue; P1 jumps there at 30+). Alerts due within 15 minutes
get a nudge flag; unassigned P1 alerts are flagged for immediate
assignment. Applying escalates breached alerts through the existing
audited alert workflow (priority P1, SLA reset, escalation counted),
capped at 3 auto-escalations per alert — beyond that it reports only,
never loops. Nudges/assignment stay human SOC decisions.
