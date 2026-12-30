# API stability — v1.0.0

`/api/v1` request/response fields are frozen as of the v1.0.0 stable
release (Phase 4 Upgrade). Allowed: new optional fields/endpoints.
Breaking changes require `/api/v2`. See `docs/migration-v1.md` for the
v0.9.0 → v1.0.0 behaviour changes (body-size cap, safe request IDs,
numeric bounds — no breaking contract changes).

Package metadata is final in `pyproject.toml`, but the package is not
published to PyPI yet; publishing needs the project owner's PyPI
account and explicit approval.

Stable API does not mean production banking software: BankShield AI
remains a defensive prototype on synthetic data only.
