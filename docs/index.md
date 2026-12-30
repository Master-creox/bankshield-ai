# BankShield AI — Documentation Index (v1.3.0, Phase 5)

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
- [Phase 5](phase5.md) — streaming, fraud rings, risk journey, ML registry
- [Adaptive defence](adaptive-defence.md) — Phase 4
- [Analyst workflow](analyst-workflow.md) — v1.1.0
- [Compliance mapping](compliance-mapping.md) — honest mapping, not certification
- [Migration to v1](migration-v1.md)

## Phase 5 endpoints (v1.3.0)
- `GET /api/v1/stream/status` + `POST /api/v1/stream/simulate` — Kafka-like simulation
- `GET /api/v1/graph/fraud-rings` — graph clustering
- `GET /api/v1/customers/{id}/risk-journey` — risk timeline
- `GET /api/v1/models/registry` — ML registry simulation

## Final endpoints (v1.2.0)
- `GET /api/v1/simulation/suite` — end-to-end attack simulation (synthetic)
- `GET /api/v1/executive/summary` + `/executive` — executive dashboard
- `GET /api/v1/compliance/mapping` — RBI/PCI-DSS/ISO themes, `certified:false`
