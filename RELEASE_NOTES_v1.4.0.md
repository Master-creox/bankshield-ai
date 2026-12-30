# BankShield AI v1.4.0 — Phase 5 Upgrade 1

Phase 5 Upgrade 1 of the BankShield AI defensive bank fraud firewall
prototype. **Synthetic data only; prototype, not production banking
software.** No real Kafka/streaming platform, bank system, customer, or
ML training data is used.

## What's new

- **Stream backpressure simulation** — bounded in-process queue with
  pressure levels (normal/elevated/critical), `reject` policy (producer
  told to retry, never a silent drop) and `drop_oldest` policy (drops
  always counted), burst-vs-consumer simulation with peak pressure.
- **Dead-letter queue** — poison/schema-violating records retry up to
  max attempts, then park in the DLQ with failure reason; analyst
  inspection and audited replay with optional schema fix.
- **Fraud ring visualization data** — SVG-ready nodes/edges with
  deterministic circular layout, transfer/shared-device/shared-IP edge
  types, legend and canvas size. Review signal, not proof.
- **Model A/B test simulation** — champion vs challenger with stable
  hash bucketing on synthetic outcomes, per-variant precision/recall/
  F1, inconclusive verdict on small samples, `auto_promoted: false`
  always; no real traffic split.
- **Alert correlation engine** — same-account clusters and same-type
  burst clusters with correlation score, hypothesis, recommended
  action and dedupe suggestion for SOC triage.
- Dashboard Phase 5 Upgrade 1 branding/panels, `docs/phase5-upgrade-1.md`,
  SBOM regenerated.

## Verification

- **163 tests passing** (152 previous + 11 new Phase 5 Upgrade 1).
- Demo unchanged: 1,113 attempted synthetic transactions, detection at
  transaction #1, 100% synthetic amount protected, normal traffic
  0 held/blocked.

## Honest scope

Additive `/api/v1` endpoints only (API freeze kept). Package metadata
final; **not published to PyPI** — pending owner account/approval.
