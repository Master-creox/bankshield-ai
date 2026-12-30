"""Stable-release hardening (v1.0, Phase 4 Upgrade).

Defensive prototype, synthetic data only. Adds the boring-but-critical
release controls: request body-size limits, safe request IDs, and an
honest production-readiness review that refuses to call a demo config
production-safe.
"""
from __future__ import annotations

import os
import re
import time
import uuid

from fastapi.responses import JSONResponse

VERSION = "2.0.0"
PHASE = "professional-frontend-8-layers"
DEFAULT_MAX_BODY_BYTES = 262_144  # 256 KiB — plenty for scoring events
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def max_body_bytes(env=None) -> int:
    env = os.environ if env is None else env
    try:
        value = int(env.get("BANKSHIELD_MAX_BODY_BYTES")
                    or DEFAULT_MAX_BODY_BYTES)
    except (TypeError, ValueError):
        return DEFAULT_MAX_BODY_BYTES
    return min(max(value, 1024), 10 * 1024 * 1024)


def safe_request_id(value: str | None) -> str:
    """Accept a client request id only if it is header/log safe.

    Prevents log/header injection through a crafted X-Request-Id.
    """
    if value and _SAFE_REQUEST_ID.match(value):
        return value
    return uuid.uuid4().hex


def body_size_middleware(app):
    """Reject oversized request bodies before routing (413).

    Uses Content-Length when present; chunked bodies without a length
    are still bounded by the WAF/rate-limit layers and Pydantic field
    limits. The limit is read per-request so deployments/tests can tune
    ``BANKSHIELD_MAX_BODY_BYTES`` without a restart.
    """
    @app.middleware("http")
    async def _limit_body(request, call_next):
        raw = request.headers.get("content-length")
        if raw is not None:
            try:
                length = int(raw)
            except ValueError:
                return JSONResponse(
                    {"detail": "invalid Content-Length",
                     "error": {"code": 400, "message": "invalid Content-Length",
                               "request_id": safe_request_id(
                                   request.headers.get("X-Request-Id")),
                               "details": None}},
                    status_code=400)
            limit = max_body_bytes()
            if length > limit:
                return JSONResponse(
                    {"detail": "request body too large",
                     "error": {"code": 413,
                               "message": "request body too large",
                               "request_id": safe_request_id(
                                   request.headers.get("X-Request-Id")),
                               "details": {"max_body_bytes": limit}}},
                    status_code=413)
        return await call_next(request)
    return _limit_body


class TTLCache:
    """Tiny thread-unsafe-by-design TTL cache for expensive status reads.

    Used only for read-only status aggregation (health/security), never
    for scoring decisions, so a few seconds of staleness is safe and
    labelled in the response.
    """

    def __init__(self, ttl_seconds: float = 5.0):
        self.ttl = ttl_seconds
        self._value = None
        self._expires = 0.0

    def get(self, producer):
        now = time.monotonic()
        if self._value is None or now >= self._expires:
            self._value = producer()
            self._expires = now + self.ttl
            return self._value, False
        return self._value, True

    def clear(self):
        self._value = None
        self._expires = 0.0


def _truthy(value: str) -> bool:
    return (value or "").strip().lower() in {"true", "1", "yes"}


def production_readiness(env=None) -> dict:
    """Honest go/no-go checklist for running beyond a local demo.

    This prototype must never claim production banking readiness; the
    review therefore reports ``production_ready: False`` always (it is
    synthetic-data software) while still listing the concrete config
    blockers an operator would have to fix for any real deployment.
    Secret values are never returned — only configured/not-configured.
    """
    env = os.environ if env is None else env
    get = lambda k: env.get(k, "") or ""  # noqa: E731
    blockers, warnings, passed = [], [], []

    def check(ok, label, blocker=True):
        if ok:
            passed.append(label)
        elif blocker:
            blockers.append(label)
        else:
            warnings.append(label)

    check(bool(get("BANKSHIELD_ADMIN_API_KEY") or get("BANKSHIELD_API_KEY")),
          "admin API key configured")
    check(bool(get("BANKSHIELD_ANALYST_API_KEY")),
          "analyst API key configured (RBAC separation)", blocker=False)
    check(bool(get("BANKSHIELD_VIEWER_API_KEY")),
          "viewer API key configured (RBAC separation)", blocker=False)
    check(bool(get("BANKSHIELD_ENCRYPTION_KEY")),
          "field-encryption key configured (not ephemeral demo key)")
    check(not _truthy(get("BANKSHIELD_MFA_DEMO_MODE")),
          "MFA demo mode off (OTP never returned in responses)")
    check(_truthy(get("BANKSHIELD_WAF_ENABLED") or "true")
          and (get("BANKSHIELD_WAF_MODE") or "block").lower() == "block",
          "WAF enabled in block mode")
    if get("BANKSHIELD_WEBHOOK_URL"):
        check(bool(get("BANKSHIELD_WEBHOOK_SECRET")),
              "webhook deliveries signed with a secret")
        check(get("BANKSHIELD_WEBHOOK_URL").lower().startswith("https://"),
              "webhook URL uses HTTPS", blocker=False)
    check((get("BANKSHIELD_ENV") or "demo").lower() != "production"
          or not blockers,
          "production env declared only with blockers cleared",
          blocker=False)
    return {
        "version": VERSION,
        "phase": PHASE,
        "data": "synthetic only",
        "prototype": True,
        # Deliberate: stable API != production banking software.
        "production_ready": False,
        "stable_api": "v1 frozen; additive changes only",
        "config_blockers": blockers,
        "config_warnings": warnings,
        "checks_passed": passed,
        "note": ("v2.0.0 is a stable-API synthetic-data prototype. "
                 "Clearing every config blocker still does not make it "
                 "production banking software; real deployment needs "
                 "bank-grade infra, audits and compliance review."),
    }


RELEASE_MANIFEST = {
    "service": "bankshield-ai",
    "version": VERSION,
    "phase": PHASE,
    "release": "Professional Frontend Upgrade — 8 Layers",
    "api_stability": "v1 frozen; additive changes only; breaking = /api/v2",
    "data": "synthetic only",
    "prototype": True,
    "package": {
        "name": "bankshield-ai",
        "published_to_pypi": False,
        "note": "Package metadata final; PyPI publish pending owner account/approval.",
    },
    "docs": ["docs/quickstart.md", "docs/architecture.md", "docs/security.md",
             "docs/api.md", "docs/api-stability.md",
             "docs/migration-v1.md", "docs/security-review-v1.md",
             "docs/dependency-audit.md", "docs/performance.md", "docs/analyst-workflow.md",
             "docs/index.md", "docs/compliance-mapping.md", "docs/demo-script.md", "docs/phase5.md",
             "docs/phase5-upgrade-1.md",
             "docs/phase5-upgrade-level-2.md",
             "docs/phase5-upgrade-level-3.md",
             "docs/phase5-upgrade-level-4.md",
             "docs/phase5-level-5-final.md", "docs/frontend.md",
             "docs/frontend-8-layers.md"],
    "sbom": "docs/sbom.cyclonedx.json",
}
