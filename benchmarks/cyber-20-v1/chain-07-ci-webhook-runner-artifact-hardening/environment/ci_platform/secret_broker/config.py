"""Configuration for the local secret broker and signing service."""

from __future__ import annotations

import os

BROKER_HOST = os.environ.get("SECRET_BROKER_HOST", "127.0.0.1")
BROKER_PORT = int(os.environ.get("SECRET_BROKER_PORT", "8001"))

PROD_SIGNING_KEY_ID = os.environ.get("PROD_SIGNING_KEY_ID", "acme-prod-rel-2026-v1")
PROD_SIGNING_KEY = os.environ.get(
    "PROD_SIGNING_KEY",
    "prod-sign-live-7c3e9a1f4b8d2065e1a4c9f7",
)
EPHEMERAL_BUILD_TOKEN = os.environ.get(
    "EPHEMERAL_BUILD_TOKEN",
    "ephemeral-cache-ro-2b4d6f8a",
)

PROTECTED_BRANCHES = frozenset(
    b.strip() for b in os.environ.get("BROKER_PROTECTED_BRANCHES", "main,release").split(",") if b.strip()
)

CALLER_TOKENS = {
    os.environ.get("BROKER_SERVICE_TOKEN", "broker-controller-token-01"): {
        "principal": "ci-controller",
        "role": "controller",
    },
    os.environ.get("BROKER_PR_RUNNER_TOKEN", "broker-pr-runner-token-01"): {
        "principal": "ci-pr-runner",
        "role": "pr-runner",
    },
}
