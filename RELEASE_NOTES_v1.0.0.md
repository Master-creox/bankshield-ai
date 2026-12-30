# BankShield AI v1.0.0 — Phase 4 Upgrade: Stable

Stable-release hardening of the BankShield AI defensive bank fraud
firewall prototype. **Synthetic data only** — no real bank system is
connected, scanned or touched, and v1.0.0 means a stable `/api/v1`
contract, not production banking software.

## What's new

- **Security review fixes** (`docs/security-review-v1.md`): request
  body-size cap (256 KiB default, `413` beyond), safe `X-Request-Id`
  allow-list (no header/log injection), numeric input bounds with
  `422` outside range, dangerous-sink grep clean.
- **Production-readiness review**: admin
  `GET /api/v1/security/review` lists config blockers (missing keys,
  MFA demo mode, WAF log mode, unsigned webhooks) and honestly always
  reports `production_ready: false` for this prototype.
- **Release manifest**: `GET /api/v1/release/info` — version, API
  freeze, docs, SBOM location, PyPI status.
- **Performance**: 5-second TTL cache for the health security block
  (labelled `cache_hit`), gzip responses ≥ 1 KiB,
  `docs/performance.md`.
- **SBOM + dependency audit**: CycloneDX SBOM at
  `docs/sbom.cyclonedx.json` (regenerate with
  `python scripts/generate_sbom.py`); `pip-audit` reported no known
  vulnerabilities on 2026-12-30 (`docs/dependency-audit.md`).
- **Migration guide**: `docs/migration-v1.md` — no breaking API
  changes, no database migration required from v0.9.0.
- **Package metadata final** in `pyproject.toml` (classifiers,
  documentation/changelog URLs). **Not published to PyPI** —
  publishing needs the project owner's PyPI account and approval.

## Verification

- 127 tests passing (115 previous + 12 new v1.0 hardening tests).
- Demo replay: 1,113 attempted synthetic transactions, detection at
  transaction #1, 100% of ₹83.57 crore (synthetic) protected, normal
  traffic 0 held/blocked.
- Live local server verified: health v1.0.0/phase 4-upgrade, release
  info, security review, body-size 413, dashboard v1.0.0.

## Honest limits

MFA, deepfake/voice and federated-learning features remain
simulations. Postgres is ready-but-unverified; SQLite is the verified
store. Real deployment would need bank-grade infrastructure,
independent audits and regulatory compliance review.
