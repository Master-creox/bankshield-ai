# BankShield AI v1.5.0 — Phase 5 Upgrade Level 2

Phase 5 Upgrade Level 2 of the BankShield AI defensive bank fraud
firewall prototype. **Synthetic data only; prototype, not production banking software.** No real Kafka/streaming platform, bank system,
customer, or ML training data is used.

## What's new

- **Stream exactly-once simulation** — idempotent producer
  (producer_id + sequence dedupe) plus consumer dedupe ledger, so
  producer retries and crash/replay re-deliveries never apply a record
  twice; duplicates always counted, never silent.
- **Fraud-ring case linking** — dry-run plan maps each detected ring to
  one SOC case with matching open alerts; applying is idempotent
  (no duplicate cases on re-run), tenant-scoped, P1 at ring risk 85+.
- **SHAP-like explainability simulation** — additive feature
  contributions (baseline + contributions = score), waterfall-sorted,
  unknown features rejected; transparent simulation weights, not a
  real SHAP explainer or trained model.
- **Analyst SLA escalation engine** — breached/near-breach/unassigned-P1
  plan with analyst → SOC lead → duty manager ladder; applying uses the
  audited alert workflow, capped at 3 auto-escalations per alert.
- Dashboard Phase 5 Upgrade Level 2 branding/panels,
  `docs/phase5-upgrade-level-2.md`, SBOM regenerated.

## Verification

- **177 tests passing** (163 previous + 14 new Phase 5 Upgrade Level 2).
- Demo unchanged: 1,113 attempted synthetic transactions, detection at
  transaction #1, 100% synthetic amount protected, normal traffic
  0 held/blocked.

## Honest scope

Additive `/api/v1` endpoints only (API freeze kept). Package metadata
final; **not published to PyPI** — pending owner account/approval.
