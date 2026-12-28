"""Signed webhook alert notifications (v0.3).

Config via environment only — no hardcoded URL or secret:
- BANKSHIELD_WEBHOOK_URL    receiver endpoint (unset = disabled, honest status)
- BANKSHIELD_WEBHOOK_SECRET HMAC-SHA256 signing secret (optional but recommended)

Payload is JSON; signature header ``X-BankShield-Signature: sha256=<hex>``
lets the receiver verify authenticity. Delivery is best-effort with a
short timeout and every attempt is logged (store.webhook_deliveries).
"""
from __future__ import annotations
import hashlib, hmac, json, os, urllib.request

def sign_payload(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

def verify_signature(body: bytes, secret: str, signature: str) -> bool:
    return hmac.compare_digest(sign_payload(body, secret), signature or "")

class WebhookNotifier:
    def __init__(self, url: str | None = None, secret: str | None = None,
                 transport=None, timeout: float = 3.0):
        self.url = url if url is not None else os.environ.get("BANKSHIELD_WEBHOOK_URL", "")
        self.secret = secret if secret is not None else os.environ.get("BANKSHIELD_WEBHOOK_SECRET", "")
        self.transport = transport  # callable(url, body, headers) -> status int (tests)
        self.timeout = timeout
    @property
    def enabled(self) -> bool: return bool(self.url)
    def status(self) -> dict:
        return {"enabled": self.enabled,
                "signed": bool(self.secret),
                "url_configured": bool(self.url)}
    def send(self, event_type: str, payload: dict) -> dict:
        if not self.enabled:
            return {"delivered": False, "reason": "webhook not configured", "status": None}
        body = json.dumps({"event": event_type, "data": payload},
                          default=str).encode()
        headers = {"Content-Type": "application/json",
                   "X-BankShield-Event": event_type}
        if self.secret:
            headers["X-BankShield-Signature"] = sign_payload(body, self.secret)
        try:
            if self.transport is not None:
                status = int(self.transport(self.url, body, headers))
            else:
                req = urllib.request.Request(self.url, data=body, headers=headers,
                                             method="POST")
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    status = resp.status
            return {"delivered": 200 <= status < 300, "status": status,
                    "signed": bool(self.secret)}
        except Exception as exc:  # best-effort: never break scoring
            return {"delivered": False, "status": None, "error": type(exc).__name__}
