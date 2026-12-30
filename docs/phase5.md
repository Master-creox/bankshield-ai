# Phase 5 (v1.3.0) — Streaming, Fraud Rings, Risk Journey, ML Registry

Defensive **prototype, synthetic data only**. No real Kafka cluster, bank
system, customer, or ML training data is used.

## Real-time streaming simulation
Kafka-like in-process broker: topics, partitions (key hashing), offsets,
consumer groups, poll/commit and lag.
- `GET /api/v1/stream/status`
- `POST /api/v1/stream/publish` · `GET /api/v1/stream/poll`
- `POST /api/v1/stream/commit` · `POST /api/v1/stream/simulate?count=30`

This simulates the streaming pattern for learning/demo. Production would
use a real broker with durability, replication and schema governance.

## Fraud ring detection
Union-find graph clustering over transfers plus shared device/IP.
- `GET /api/v1/graph/fraud-rings?min_size=3`

A ring is an analyst review signal, never proof of fraud by itself.

## Customer risk journey
Chronological decision + alert timeline for one synthetic account, with
peak/latest risk and trend.
- `GET /api/v1/customers/{account_id}/risk-journey`

## ML model registry simulation
Champion/challenger versioning, synthetic example metrics, promotion and
drift check. No real model was trained on bank data.
- `GET /api/v1/models/registry` · `POST /api/v1/models/registry` (admin)
- `GET /api/v1/models/{name}/compare`
- `POST /api/v1/models/{name}/{version}/promote` (admin)
- `GET /api/v1/models/{name}/drift?current_f1=0.90`
