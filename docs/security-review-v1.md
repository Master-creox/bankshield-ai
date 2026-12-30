# Security review — v1.0.0 stable release

Scope: the BankShield AI codebase in this repository. Defensive
prototype, **synthetic data only**; no real bank system was connected,
scanned or touched. Review date: 2026-12-30.

## Method

- Grep audit for dangerous sinks (`eval`, `exec`, `pickle`,
  `shell=True`, `verify=False`, permissive CORS) — **none found**.
- Auth review: RBAC role keys from environment only, constant-time key
  comparison (`secrets.compare_digest`), no hardcoded secrets.
- Dependency audit with `pip-audit` (see `docs/dependency-audit.md`)
  and a CycloneDX SBOM (`docs/sbom.cyclonedx.json`, regenerable via
  `python scripts/generate_sbom.py`).
- Full test suite, including WAF, MFA, audit-chain tamper, backup
  checksum and tenant-isolation tests.

## Fixed in v1.0.0

1. **Unbounded request bodies** — a client could POST arbitrarily
   large payloads. Now capped (256 KiB default, `413` beyond,
   `BANKSHIELD_MAX_BODY_BYTES`).
2. **Request-ID injection** — a crafted `X-Request-Id` was echoed into
   response headers/logs verbatim. Now allow-listed
   (`[A-Za-z0-9._-]{1,64}`), otherwise replaced with a generated ID.
3. **Unbounded numeric inputs** — amount, session risk, liveness/clone
   probabilities and abuse counters now have explicit ranges (`422`
   outside), closing overflow/negative-value edge cases in scoring.
4. **Demo config could look production-safe** — new admin
   `GET /api/v1/security/review` lists config blockers and always
   reports `production_ready: false` for this prototype.

## Carried-over protections (verified still present)

WAF pattern blocking with audit, security headers (CSP, nosniff,
frame-deny, HSTS on HTTPS), field encryption vault (env key, masked
listing, audited reveal), hashed-OTP MFA with lockout + device
binding, audit hash chain with tamper detection, checksummed
backup/restore, multi-tenant isolation, signed webhooks with retry +
dead-letter, per-IP rate limiting, structured errors that never leak
stack traces or secret values.

## Known limits (honest)

- Demo mode (no API keys) disables auth by design for local use;
  `/api/v1/health` and the security review say so plainly.
- MFA/deepfake/federated features are **simulations** — no real SMS,
  voice/video model, or cross-bank training runs here.
- Postgres support is parsed/ready but not integration-verified;
  SQLite is the verified store.
- Stable API ≠ production banking software. Real deployment would
  need bank-grade infrastructure, independent audits and regulatory
  compliance review.
