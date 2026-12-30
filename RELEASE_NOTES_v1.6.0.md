# BankShield AI v1.6.0 — Phase 5 Upgrade Level 3

Phase 5 Upgrade Level 3 of the BankShield AI defensive bank fraud
firewall prototype. **Synthetic data only; prototype, not production banking software.** No real Kafka/schema registry, bank system,
customer, protected-attribute data, or ML training data is used.

## What's new

- **Stream schema registry simulation** — versioned subjects with
  BACKWARD/FORWARD/FULL compatibility gates; incompatible
  registrations refused with reasons (409), SHA-256 fingerprints,
  payload validation with unknown-field warnings (never silent).
- **Fraud-ring temporal evolution** — cumulative time-window
  snapshots with Jaccard member-overlap tracking: formed/expanded/
  stable events, new members, per-window activity and ring growth.
  Review signal, not proof.
- **Model fairness audit simulation** — synthetic operational
  cohorts (channel/account age only, no protected attributes):
  selection rate, TPR/FPR/precision per cohort, demographic-parity
  and equal-opportunity gaps, four-fifths ratio, pass/review verdict
  with findings. Not fairness certification.
- **SOC shift handover report** — tenant-scoped queue/SLA/case/
  watchlist snapshot with next actions, JSON + Markdown, checksum.
- Dashboard Phase 5 Upgrade Level 3 branding/panels,
  `docs/phase5-upgrade-level-3.md`, SBOM regenerated.

## Verification

- **194 tests passing** (177 previous + 17 new Phase 5 Upgrade Level 3).
- Demo unchanged: 1,113 attempted synthetic transactions, detection at
  transaction #1, 100% synthetic amount protected, normal traffic
  0 held/blocked.

## Honest scope

Additive `/api/v1` endpoints only (API freeze kept). Package metadata
final; **not published to PyPI** — pending owner account/approval.
