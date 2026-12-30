# Migration guide — v0.9.0 → v1.0.0 (Phase 4 Upgrade, Stable)

BankShield AI remains a **defensive prototype on synthetic data only**.
v1.0.0 means the `/api/v1` contract is stable, not that this is
production banking software.

## Breaking changes

None for API clients. `/api/v1` stays additive-only; a breaking change
would ship as `/api/v2` (see `docs/api-stability.md`).

Behaviour changes to be aware of:

| Area | v0.9.0 | v1.0.0 |
|---|---|---|
| Version / phase | `0.9.0` / `4` | `1.0.0` / `4-upgrade` |
| Request body size | unbounded | 256 KiB default, `413` above it (`BANKSHIELD_MAX_BODY_BYTES`, 1 KiB–10 MiB) |
| `X-Request-Id` | echoed as sent | accepted only if `[A-Za-z0-9._-]{1,64}`, else replaced |
| Numeric inputs | mostly unbounded | amount ≤ ₹1,00,00,00,000, `session_risk` 0–100, liveness/clone scores 0–1, counters capped — out-of-range = `422` |
| Health security block | computed per request | 5-second TTL cache, labelled `cache_hit` |
| Responses | plain | gzip for bodies ≥ 1 KiB when the client accepts it |

## New endpoints

- `GET /api/v1/release/info` — stable release manifest (version, API
  freeze, docs list, SBOM location, PyPI status).
- `GET /api/v1/security/review` — admin-role production-readiness
  review. It always reports `production_ready: false` for this
  synthetic-data prototype and lists concrete config blockers
  (missing keys, MFA demo mode, WAF log mode, unsigned webhooks).

## Upgrade steps

```bash
git pull
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
bankshield config-check
```

No database migration is required: the SQLite schema is unchanged from
v0.9.0, and existing audit hash chains keep verifying. Back up first
with the v0.6 checksummed export (`GET /api/v1/backup/export`, admin)
before upgrading any long-lived demo.

## Package

Package metadata is final in `pyproject.toml` (name `bankshield-ai`,
version `1.0.0`). It is **not published to PyPI yet** — publishing
needs the project owner's PyPI account and explicit approval. Until
then install from the repository.
