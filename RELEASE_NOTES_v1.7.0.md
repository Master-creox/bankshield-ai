# BankShield AI v1.7.0 — Phase 5 Upgrade Level 4

Phase 5 Upgrade Level 4 of the BankShield AI defensive bank fraud
firewall prototype. **Synthetic data only; prototype, not production banking software.** No real streaming platform, bank system,
customer, or ML training/serving data is used.

## What's new

- **Stream windowing / aggregation simulation** — event-time
  tumbling/hopping/session windows per key with watermark and
  allowed lateness; late events counted and reported, never silently
  merged. Bounded ingest buffer, checksummed aggregates.
- **Fraud-ring risk forecasting** — linear-trend extrapolation of
  ring size/amount/risk over evolution history with fit and
  confidence labels; growing high-risk rings flagged for priority
  review. Planning aid, not proof, not a prediction about real
  people.
- **Model monitoring dashboard data** — seeded synthetic series per
  champion (F1 drift, latency, throughput, error rate, feature PSI);
  threshold breaches raise monitoring alerts for analyst review.
  Nothing auto-retrains or auto-promotes.
- **Incident timeline reconstruction** — tenant-scoped chronological
  merge of synthetic decisions/alerts/cases/audit with phase
  classification (detection/escalation/containment/resolution),
  gaps, duration, Markdown export and checksum.
- Dashboard Phase 5 Upgrade Level 4 branding/panels,
  `docs/phase5-upgrade-level-4.md`, SBOM regenerated.

## Verification

- **211 tests passing** (194 previous + 17 new Phase 5 Upgrade Level 4).
- Demo unchanged: 1,113 attempted synthetic transactions, detection
  at transaction #1, 100% synthetic amount protected, normal traffic
  0 held/blocked.

## Honest scope

Additive `/api/v1` endpoints only (API freeze kept). Package metadata
final; **not published to PyPI** — pending owner account/approval.
