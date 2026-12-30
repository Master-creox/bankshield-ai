# Dependency audit — v1.0.0

BankShield AI is a synthetic-data prototype; its runtime dependencies are deliberately minimal (4 packages). The SBOM
at `docs/sbom.cyclonedx.json` is the machine-readable inventory;
regenerate it after any dependency change:

```bash
python scripts/generate_sbom.py
```

## Declared runtime dependencies

| Package | Declared range | Why | License |
|---|---|---|---|
| fastapi | `>=0.110` | API framework | MIT |
| uvicorn | `>=0.29` | ASGI server | BSD-3-Clause |
| pydantic | `>=2.0` | Request validation | MIT |
| cryptography | `>=42.0` | Fernet field encryption (stdlib HMAC fallback exists) | Apache-2.0 OR BSD-3-Clause |

Dev-only: `pytest`, `httpx` (tests), `build` (package builds). The SDK
in `sdk/` and the demo/benchmark scripts use the standard library only.

## Audit result (2026-12-30)

```bash
.venv/bin/pip-audit -r requirements.txt
# No known vulnerabilities found
```

Installed versions at audit time are recorded in the SBOM. Re-run the
audit before every release and whenever a range floor is raised; a
clean result is a point-in-time statement, not a guarantee.

## Policy

- No new runtime dependency without a stdlib-first justification.
- Keys/secrets never come from packages or code — environment only.
- Pin floors, not exact versions, so security patches flow in; the
  SBOM records what was actually tested.
