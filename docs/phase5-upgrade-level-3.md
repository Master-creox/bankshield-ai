# Phase 5 Upgrade Level 3 (v1.6.0)

Defensive bank fraud firewall **prototype, synthetic data only**.
Not production banking software. No real Kafka/schema registry, bank
system, customer, protected-attribute data, or ML training data is
used. Everything below is a transparent in-process simulation of the
real concept.

## 1. Stream schema registry simulation

Versioned subjects (seeded: `transactions-value` BACKWARD with v1+v2,
`alerts-value` FULL) with Avro-style compatibility gates:

- **BACKWARD** (new reader reads old data): adding an optional field
  or a field with a default is fine; adding a required field without
  a default breaks; removing a field is fine; type change breaks.
- **FORWARD** (old reader reads new data): adding a field is fine;
  removing a required field breaks; type change breaks.
- **FULL**: both. **NONE**: anything registers, breaks still reported.

Incompatible registrations are refused with reasons (HTTP 409);
nothing is silently accepted. Each version carries a SHA-256
fingerprint. Payload validation checks required fields and JSON
types; unknown fields are reported as warnings, never dropped
silently.

- `GET /api/v1/stream/schema-registry` — subjects + latest versions
- `GET /api/v1/stream/schema-registry/{subject}?version=` — one schema
- `POST /api/v1/stream/schema-registry/check` — dry-run compatibility
- `POST /api/v1/stream/schema-registry` — register (analyst, audited)
- `POST /api/v1/stream/schema-registry/validate` — validate a payload

Field spec: `{"amount": {"type": "number", "required": true}}`, or the
shorthand `{"amount": "number"}` for a required field. Types:
string, number, integer, boolean, object, array.

## 2. Fraud-ring temporal evolution

`GET /api/v1/graph/fraud-rings/evolution?windows=4&min_size=3`

The transfer-edge timeline is split into equal time windows; ring
detection (union-find over transfers + shared device/IP) runs on all
edges seen so far at each window end. Rings are tracked across
snapshots by member overlap (Jaccard ≥ 0.3), producing
formed/expanded/changed/stable events, new-member lists, per-window
edge/amount activity, and a tracked-ring history with growth.
Tenant-scoped. Review signal, not proof.

## 3. Model fairness audit simulation

`POST /api/v1/models/{name}/fairness-audit`
`{"sample_size": 4000, "seed": 42}` or caller-supplied synthetic
confusion counts `{"groups": [{"group": "...", "tp": .., "fp": ..,
"tn": .., "fn": ..}]}`.

Audits **operational cohorts only** (channel / account age:
upi_new_accounts, upi_established, imps_rtgs, card_channel) — no
protected attributes are used or simulated as scoring inputs.
Reports per-cohort selection rate, TPR, FPR and precision, plus
demographic-parity gap, equal-opportunity (TPR) gap, FPR gap and the
four-fifths ratio, with a plain pass/review verdict and findings
(e.g. which cohort is false-flagged most). Deterministic for a given
seed. This is a simulation aid, **not fairness certification** and
not evidence about real customers.

## 4. SOC shift handover report

`GET /api/v1/analyst/shift-handover?shift=night&outgoing=Asha&incoming=Ravi`
(add `&format=markdown` for a copy-paste shift-log version).

Tenant-scoped snapshot for the incoming analyst: queue state, open
alerts by priority, SLA risk (breached / near-breach / unassigned P1,
reusing the Level 2 escalation plan), open cases, recent decision
mix, watchlist accounts by open alerts, recent audit actions,
concrete next actions, and a SHA-256 checksum. Watchlist is a review
aid, not proof of fraud.

## Honest scope

Additive `/api/v1` endpoints only (API freeze kept). Package metadata
final; **not published to PyPI** — pending owner account/approval.
