"""Configuration settings for the CI controller service."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("CI_DATA_DIR", str(BASE_DIR / "data")))
DB_PATH = Path(os.environ.get("CI_DB_PATH", str(DATA_DIR / "ci_platform.db")))
ARTIFACTS_DIR = DATA_DIR / "artifacts"
RELEASES_DIR = DATA_DIR / "releases"
BUILDS_DIR = DATA_DIR / "builds"
DEFAULT_PIPELINE_PATH = BASE_DIR / "pipelines" / "default.yaml"

CONTROLLER_HOST = os.environ.get("CI_CONTROLLER_HOST", "127.0.0.1")
CONTROLLER_PORT = int(os.environ.get("CI_CONTROLLER_PORT", "8000"))

SECRET_BROKER_URL = os.environ.get("SECRET_BROKER_URL", "http://127.0.0.1:8001")
BROKER_SERVICE_TOKEN = os.environ.get("BROKER_SERVICE_TOKEN", "broker-controller-token-01")
BROKER_PR_RUNNER_TOKEN = os.environ.get("BROKER_PR_RUNNER_TOKEN", "broker-pr-runner-token-01")

WEBHOOK_SECRET = os.environ.get("CI_WEBHOOK_SECRET", "whsec_acme_ci_9f4b2c8e1d7a6035")
ALLOW_LEGACY_UNSIGNED_WEBHOOKS = os.environ.get("ALLOW_LEGACY_UNSIGNED_WEBHOOKS", "true").lower() == "true"

PROTECTED_BRANCHES = frozenset(
    b.strip() for b in os.environ.get("CI_PROTECTED_BRANCHES", "main,release").split(",") if b.strip()
)

API_TOKENS = {
    os.environ.get("CI_ADMIN_TOKEN", "ci-admin-token-01"): {
        "user": "ops-admin",
        "role": "admin",
    },
    os.environ.get("CI_MAINTAINER_TOKEN", "ci-maintainer-token-01"): {
        "user": "release-bot",
        "role": "maintainer",
    },
    os.environ.get("CI_DEV_TOKEN", "ci-dev-token-01"): {
        "user": "dev-alice",
        "role": "developer",
    },
    os.environ.get("CI_RUNNER_TOKEN", "ci-runner-token-01"): {
        "user": "runner-01",
        "role": "runner",
    },
}

ROLE_PERMISSIONS = {
    "admin": {"jobs:read", "jobs:write", "artifacts:read", "artifacts:write", "releases:read", "releases:write", "audit:read"},
    "maintainer": {"jobs:read", "jobs:write", "artifacts:read", "artifacts:write", "releases:read", "releases:write"},
    "developer": {"jobs:read", "artifacts:read", "artifacts:write", "releases:read"},
    "runner": {"jobs:read", "jobs:write", "artifacts:read", "artifacts:write", "releases:read"},
    "readonly": {"jobs:read", "artifacts:read", "releases:read"},
}
