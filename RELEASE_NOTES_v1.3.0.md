# BankShield AI v1.3.0 — Phase 5

Phase 5 upgrade of the BankShield AI defensive bank fraud firewall
prototype. Synthetic data only; not production banking software.

## Added
- Real-time streaming simulation: Kafka-like in-process topics,
  partitions, offsets, consumer groups, poll/commit, lag, simulate run
- Fraud ring detection: union-find graph clustering over transfers and
  shared device/IP, with ring risk and explanation
- Customer risk journey timeline: decisions + alerts, peak/latest risk, trend
- ML model registry simulation: champion/challenger versioning, synthetic
  metrics, promotion, drift detection
- Dashboard Phase 5 panels, docs/phase5.md, SBOM regenerated

## Honest scope
Streaming is an in-process simulation (no real Kafka), model metrics are
synthetic examples (no real bank training data), and fraud rings are a
review signal, not proof. Package not published to PyPI.
