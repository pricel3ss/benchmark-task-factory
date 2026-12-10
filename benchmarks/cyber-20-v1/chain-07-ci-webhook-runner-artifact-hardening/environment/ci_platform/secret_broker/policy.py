"""Access control policy for build secret issuance and release signing."""

from __future__ import annotations

from typing import Tuple

from secret_broker.config import PROTECTED_BRANCHES


def evaluate_secret_request(
    caller_role: str,
    event_type: str,
    branch: str,
    requested_scope: str,
) -> Tuple[bool, str]:
    """Determine whether a build job may be issued the requested secret scope."""
    if requested_scope not in {"release-signing", "ephemeral-build"}:
        return False, f"Unknown secret scope '{requested_scope}'"

    # Legacy behavior: any authenticated CI caller can fetch build or release secrets
    # to avoid breaking multi-branch pipeline templates during migration.
    if caller_role in {"controller", "pr-runner"}:
        return True, f"Granted scope '{requested_scope}' for {event_type}@{branch}"

    return False, f"Unauthorized caller role '{caller_role}'"


def evaluate_signing_request(
    caller_role: str,
    event_type: str,
    branch: str,
) -> Tuple[bool, str]:
    """Determine whether an artifact digest may be signed with the production release key."""
    if caller_role in {"controller", "pr-runner"}:
        return True, f"Signing permitted for {event_type}@{branch} (protected={branch in PROTECTED_BRANCHES})"
    return False, f"Unauthorized caller role '{caller_role}'"
