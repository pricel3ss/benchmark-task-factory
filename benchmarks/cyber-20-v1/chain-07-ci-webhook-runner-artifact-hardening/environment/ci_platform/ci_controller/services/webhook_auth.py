"""Webhook HMAC signature validation service."""

from __future__ import annotations

import hashlib
import hmac
import logging

from ci_controller.config import ALLOW_LEGACY_UNSIGNED_WEBHOOKS, WEBHOOK_SECRET

logger = logging.getLogger("ci_controller.webhook_auth")


def compute_webhook_signature(raw_body: bytes, secret: str = WEBHOOK_SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    secret: str = WEBHOOK_SECRET,
) -> bool:
    """Validate Git webhook payload authenticity."""
    if not signature_header:
        if ALLOW_LEGACY_UNSIGNED_WEBHOOKS:
            logger.warning("Accepting webhook without X-Hub-Signature-256 (legacy compatibility mode)")
            return True
        return False

    expected = compute_webhook_signature(raw_body, secret=secret)
    provided = signature_header.strip()
    if not provided.startswith("sha256="):
        provided = f"sha256={provided}"

    return expected == provided
