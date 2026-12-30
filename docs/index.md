# BankShield AI — Documentation Index (v2.0.0, Professional Frontend Upgrade — 8 Layers)

Defensive bank fraud firewall **prototype, synthetic data only**.
Not production banking software. No compliance certification is claimed.

## Start here
- [Quickstart](quickstart.md) — run locally in minutes
- [Demo script](demo-script.md) — 5-minute guided demo for reviewers
- [Architecture](architecture.md) — layers and data flow
- [API](api.md) + [OpenAPI examples](openapi-examples.md)
- [API stability](api-stability.md) — v1 frozen, additive only

## Security
- [Security](security.md)
- [Security review v1](security-review-v1.md)
- [Pentest checklist](pentest-checklist.md) — authorised own-deployment only
- [Dependency audit](dependency-audit.md) + [SBOM](sbom.cyclonedx.json)
- [Performance](performance.md)

## Features by phase
- [Frontend 8 Layers](frontend-8-layers.md) — futuristic 4D purple-blue-golden SOC UI in 8 layers
- [Frontend](frontend.md) — frontend summary
- [Phase 5 Level 5 Final](phase5-level-5-final.md) — unified control center, health score, final all-level simulation, executive Phase 5 report
- [Phase 5 Upgrade Level 4](phase5-upgrade-level-4.md) — stream windowing, ring risk forecast, model monitoring, incident timeline
- [Phase 5 Upgrade Level 3](phase5-upgrade-level-3.md) — schema registry, ring evolution, fairness audit, shift handover
- [Phase 5 Upgrade Level 2](phase5-upgrade-level-2.md) — exactly-once stream, ring case linking, SHAP-like explainability, SLA escalation
- [Phase 5 Upgrade 1](phase5-upgrade-1.md) — backpressure/dead-letter, ring visualization, A/B test, alert correlation
- [Phase 5](phase5.md) — streaming, fraud rings, risk journey, ML registry
- [Adaptive defence](adaptive-defence.md) — Phase 4
- [Analyst workflow](analyst-workflow.md) — v1.1.0
- [Compliance mapping](compliance-mapping.md) — honest mapping, not certification
- [Migration to v1](migration-v1.md)

## Phase 5 Level 5 Final endpoints (v1.8.0)
- `GET /api/v1/phase5/control-center` — unified read-only Phase 5 control center
- `GET /api/v1/phase5/health` — stream+graph+model+operations health score
- `POST /api/v1/phase5/final-simulation` — final all-level simulation (20 checks, isolated)
- `GET /api/v1/phase5/executive-report` — executive Phase 5 report (JSON/Markdown)

## Phase 5 Upgrade Level 4 endpoints (v1.7.0)
- `GET /api/v1/stream/windows/status` + `POST .../ingest|aggregate|simulate` — event-time window aggregation simulation
- `GET /api/v1/graph/fraud-rings/forecast` — ring size/amount/risk trend forecast (planning aid)
- `GET /api/v1/models/monitoring` — synthetic model monitoring dashboard data + alerts
- `GET /api/v1/incident/timeline` — reconstructed incident timeline (JSON/Markdown)

## Phase 5 Upgrade Level 3 endpoints (v1.6.0)
- `GET|POST /api/v1/stream/schema-registry` + `/check` + `/validate` — schema versions, compatibility gates, payload validation
- `GET /api/v1/graph/fraud-rings/evolution` — ring formation/growth over time windows
- `POST /api/v1/models/{name}/fairness-audit` — synthetic cohort fairness audit (not certification)
- `GET /api/v1/analyst/shift-handover` — SOC handover snapshot (JSON/Markdown)

## Phase 5 Upgrade Level 2 endpoints (v1.5.0)
- `GET /api/v1/stream/exactly-once/status` + `POST .../simulate` — idempotent producer + dedupe ledger simulation
- `GET|POST /api/v1/graph/fraud-rings/case-links` — ring-to-case plan / idempotent apply
- `POST /api/v1/models/{name}/explain` — SHAP-like additive feature contributions
- `GET /api/v1/analyst/sla-escalations` + `POST .../run` — SLA escalation plan / audited apply

## Phase 5 Upgrade 1 endpoints (v1.4.0)
- `GET /api/v1/stream/backpressure/status` + `POST .../simulate` — bounded-queue backpressure simulation
- `GET /api/v1/stream/dead-letter` + `POST .../replay` — poison-record DLQ + analyst replay
- `GET /api/v1/graph/fraud-rings/visualization` — SVG-ready ring nodes/edges
- `POST /api/v1/models/{name}/ab-test` — champion/challenger A/B simulation
- `GET /api/v1/alerts/correlation` — same-account + type-burst clusters

## Phase 5 endpoints (v1.3.0)
- `GET /api/v1/stream/status` + `POST /api/v1/stream/simulate` — Kafka-like simulation
- `GET /api/v1/graph/fraud-rings` — graph clustering
- `GET /api/v1/customers/{id}/risk-journey` — risk timeline
- `GET /api/v1/models/registry` — ML registry simulation

## Final endpoints (v1.2.0)
- `GET /api/v1/simulation/suite` — end-to-end attack simulation (synthetic)
- `GET /api/v1/executive/summary` + `/executive` — executive dashboard
- `GET /api/v1/compliance/mapping` — RBI/PCI-DSS/ISO themes, `certified:false`
