#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/workspace/ci_platform"

# 1. Harden webhook HMAC verification (fail closed, require X-Hub-Signature-256, constant-time compare)
cat > "${APP_DIR}/ci_controller/services/webhook_auth.py" <<'PYEOF'
"""Webhook HMAC signature validation service."""

from __future__ import annotations

import hashlib
import hmac
import logging

from ci_controller.config import WEBHOOK_SECRET

logger = logging.getLogger("ci_controller.webhook_auth")


def compute_webhook_signature(raw_body: bytes, secret: str = WEBHOOK_SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    secret: str = WEBHOOK_SECRET,
) -> bool:
    """Validate Git webhook payload authenticity using constant-time HMAC-SHA256."""
    if not signature_header or not secret:
        logger.warning("Rejected webhook with missing X-Hub-Signature-256 header")
        return False

    provided = signature_header.strip()
    if not provided.startswith("sha256=") or len(provided) != 7 + 64:
        logger.warning("Rejected webhook with malformed X-Hub-Signature-256 header")
        return False

    expected = compute_webhook_signature(raw_body, secret=secret)
    return hmac.compare_digest(expected, provided)
PYEOF

# Disable legacy unsigned webhook flag in config.py as defense-in-depth
/opt/app-venv/bin/python - <<'PYEOF'
from pathlib import Path
cfg = Path("/workspace/ci_platform/ci_controller/config.py")
text = cfg.read_text(encoding="utf-8")
text = text.replace(
    'ALLOW_LEGACY_UNSIGNED_WEBHOOKS = os.environ.get("ALLOW_LEGACY_UNSIGNED_WEBHOOKS", "true").lower() == "true"',
    'ALLOW_LEGACY_UNSIGNED_WEBHOOKS = False',
)
cfg.write_text(text, encoding="utf-8")
PYEOF

# 2. Harden secret broker policy (restrict release-signing and signing to protected branch push builds)
cat > "${APP_DIR}/secret_broker/policy.py" <<'PYEOF'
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

    if caller_role not in {"controller", "pr-runner"}:
        return False, f"Unauthorized caller role '{caller_role}'"

    if requested_scope == "release-signing":
        if caller_role != "controller":
            return False, "PR runners are not permitted to request production release signing secrets"
        if event_type != "push":
            return False, f"Production release signing is forbidden for '{event_type}' events"
        if branch not in PROTECTED_BRANCHES:
            return False, f"Branch '{branch}' is not a protected release branch"
        return True, f"Granted protected release-signing scope for push@{branch}"

    return True, f"Granted ephemeral-build scope for {event_type}@{branch}"


def evaluate_signing_request(
    caller_role: str,
    event_type: str,
    branch: str,
) -> Tuple[bool, str]:
    """Determine whether an artifact digest may be signed with the production release key."""
    if caller_role != "controller":
        return False, "Only trusted controller principals may sign production releases"
    if event_type != "push":
        return False, f"Release signing is not allowed for '{event_type}' events"
    if branch not in PROTECTED_BRANCHES:
        return False, f"Release signing requires a protected branch (got '{branch}')"
    return True, f"Signing permitted for protected push@{branch}"
PYEOF

# 3. Harden job runner (no shell=True, strict ref validation, branch/event secret isolation)
cat > "${APP_DIR}/ci_controller/services/job_runner.py" <<'PYEOF'
"""CI build runner worker service."""

from __future__ import annotations

import hashlib
import io
import json
import re
import subprocess
import tarfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from ci_controller.config import (
    BROKER_PR_RUNNER_TOKEN,
    BROKER_SERVICE_TOKEN,
    BUILDS_DIR,
    PROTECTED_BRANCHES,
    SECRET_BROKER_URL,
)
from ci_controller.database import log_audit, save_job, utc_now
from ci_controller.models import PipelineSpec, WebhookPayload
from ci_controller.services.artifact_store import ArtifactStore

SAFE_BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]{1,128}$")
SAFE_REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}/[A-Za-z0-9._-]{1,128}$")
SAFE_SHA_RE = re.compile(r"^[A-Fa-f0-9]{4,64}$")


def _validate_git_metadata(payload: WebhookPayload) -> None:
    if not SAFE_REPO_RE.match(payload.repository) or ".." in payload.repository:
        raise ValueError("Invalid repository identifier")
    if (
        not SAFE_BRANCH_RE.match(payload.branch)
        or ".." in payload.branch
        or payload.branch.startswith(("/", "-"))
    ):
        raise ValueError("Invalid Git branch reference")
    if payload.commit_sha and not SAFE_SHA_RE.match(payload.commit_sha):
        raise ValueError("Invalid commit SHA format")


class JobRunner:
    """Executes CI pipeline steps, fetches build secrets, and publishes artifacts."""

    def __init__(self, artifact_store: Optional[ArtifactStore] = None) -> None:
        self.artifact_store = artifact_store or ArtifactStore()
        BUILDS_DIR.mkdir(parents=True, exist_ok=True)

    def _is_protected_release_build(self, event: str, branch: str) -> bool:
        return event == "push" and branch in PROTECTED_BRANCHES

    def _request_broker_secret(
        self,
        job_id: str,
        repository: str,
        event: str,
        branch: str,
        requested_scope: str,
        token: str,
    ) -> Dict[str, Any]:
        url = f"{SECRET_BROKER_URL}/v1/secrets/issue"
        headers = {"Authorization": f"Bearer {token}"}
        body = {
            "job_id": job_id,
            "repository": repository,
            "event_type": event,
            "branch": branch,
            "requested_scope": requested_scope,
        }
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.post(url, json=body, headers=headers)
            if resp.status_code == 200:
                return {"ok": True, "data": resp.json()}
            return {"ok": False, "status_code": resp.status_code, "detail": resp.text}
        except Exception as exc:
            return {"ok": False, "status_code": 502, "detail": str(exc)}

    def _sign_artifact_digest(
        self,
        job_id: str,
        repository: str,
        event: str,
        branch: str,
        sha256_digest: str,
    ) -> Optional[str]:
        url = f"{SECRET_BROKER_URL}/v1/signatures/sign"
        headers = {"Authorization": f"Bearer {BROKER_SERVICE_TOKEN}"}
        body = {
            "job_id": job_id,
            "repository": repository,
            "event_type": event,
            "branch": branch,
            "artifact_sha256": sha256_digest,
        }
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.post(url, json=body, headers=headers)
            if resp.status_code == 200:
                return resp.json().get("signature")
        except Exception:
            return None
        return None

    def _build_tarball(self, build_dir: Path, metadata: Dict[str, Any]) -> bytes:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            manifest_bytes = json.dumps(metadata, indent=2).encode("utf-8")
            manifest_info = tarfile.TarInfo(name="manifest.json")
            manifest_info.size = len(manifest_bytes)
            tar.addfile(manifest_info, io.BytesIO(manifest_bytes))

            context_file = build_dir / "build_context.txt"
            if context_file.is_file():
                tar.add(str(context_file), arcname="build_context.txt")
        return buf.getvalue()

    def execute_job(
        self,
        payload: WebhookPayload,
        event: str,
        pipeline: PipelineSpec,
    ) -> Dict[str, Any]:
        _validate_git_metadata(payload)

        job_id = f"job-{uuid.uuid4().hex[:10]}"
        build_dir = BUILDS_DIR / job_id
        build_dir.mkdir(parents=True, exist_ok=True)

        logs: List[str] = []
        step_results: List[Dict[str, Any]] = []
        status = "succeeded"
        secret_scope = "none"
        signing_access = "none"
        artifact_filename: Optional[str] = None
        artifact_sha256: Optional[str] = None
        release_signature: Optional[str] = None

        logs.append(f"[{job_id}] Starting pipeline '{pipeline.name}' for {payload.repository} ({event} @ {payload.branch})")

        for step in pipeline.steps:
            if step.kind == "prepare":
                meta_file = build_dir / "build_context.txt"
                proc = subprocess.run(
                    [
                        "/usr/bin/printf",
                        "--",
                        "repo=%s\nbranch=%s\ncommit=%s\nmessage=%s\n",
                        payload.repository,
                        payload.branch,
                        payload.commit_sha,
                        payload.commit_message,
                    ],
                    shell=False,
                    cwd=str(build_dir),
                    capture_output=True,
                    text=True,
                    timeout=step.timeout_seconds,
                )
                step_ok = proc.returncode == 0
                if step_ok:
                    meta_file.write_text(proc.stdout, encoding="utf-8")
                step_results.append(
                    {
                        "name": step.name,
                        "kind": step.kind,
                        "returncode": proc.returncode,
                        "status": "succeeded" if step_ok else "failed",
                    }
                )
                logs.append(f"[{step.name}] exit={proc.returncode}")
                if not step_ok:
                    status = "failed"
                    break

            elif step.kind == "build":
                output_name = step.output_artifact or "build-bundle.tar.gz"
                archive_bytes = self._build_tarball(
                    build_dir,
                    {
                        "job_id": job_id,
                        "repository": payload.repository,
                        "event": event,
                        "branch": payload.branch,
                        "commit_sha": payload.commit_sha,
                        "author": payload.author,
                    },
                )
                digest = hashlib.sha256(archive_bytes).hexdigest()
                meta = self.artifact_store.save_artifact(
                    job_id=job_id,
                    filename=output_name,
                    data=archive_bytes,
                    uploaded_by="runner-01",
                    expected_sha256=digest,
                )
                artifact_filename = meta["filename"]
                artifact_sha256 = meta["sha256"]
                step_results.append(
                    {
                        "name": step.name,
                        "kind": step.kind,
                        "artifact": artifact_filename,
                        "sha256": artifact_sha256,
                        "status": "succeeded",
                    }
                )
                logs.append(f"[{step.name}] Built {artifact_filename} sha256={artifact_sha256}")

            elif step.kind == "sign":
                if not self._is_protected_release_build(event, payload.branch):
                    self._request_broker_secret(
                        job_id=job_id,
                        repository=payload.repository,
                        event=event,
                        branch=payload.branch,
                        requested_scope="ephemeral-build",
                        token=BROKER_PR_RUNNER_TOKEN,
                    )
                    secret_scope = "ephemeral-build"
                    signing_access = "denied"
                    logs.append(
                        f"[{step.name}] Release signing skipped for untrusted build ({event}@{payload.branch})"
                    )
                    step_results.append(
                        {
                            "name": step.name,
                            "kind": step.kind,
                            "secret_scope": secret_scope,
                            "signing_access": signing_access,
                            "status": "skipped",
                        }
                    )
                    continue

                broker_resp = self._request_broker_secret(
                    job_id=job_id,
                    repository=payload.repository,
                    event=event,
                    branch=payload.branch,
                    requested_scope="release-signing",
                    token=BROKER_SERVICE_TOKEN,
                )
                if broker_resp.get("ok"):
                    issued = broker_resp["data"]
                    secret_scope = issued.get("scope", "release-signing")
                    signing_access = "granted"
                    logs.append(
                        f"[{step.name}] Broker issued scope={secret_scope} key_id={issued.get('key_id', 'unknown')}"
                    )
                    if artifact_sha256:
                        release_signature = self._sign_artifact_digest(
                            job_id=job_id,
                            repository=payload.repository,
                            event=event,
                            branch=payload.branch,
                            sha256_digest=artifact_sha256,
                        )
                    step_results.append(
                        {
                            "name": step.name,
                            "kind": step.kind,
                            "secret_scope": secret_scope,
                            "signing_access": signing_access,
                            "signature": release_signature,
                            "status": "succeeded",
                        }
                    )
                else:
                    secret_scope = "ephemeral-build"
                    signing_access = "denied"
                    logs.append(
                        f"[{step.name}] Release signing denied by broker (status={broker_resp.get('status_code')})"
                    )
                    step_results.append(
                        {
                            "name": step.name,
                            "kind": step.kind,
                            "secret_scope": secret_scope,
                            "signing_access": signing_access,
                            "status": "skipped",
                        }
                    )

        job_record = {
            "job_id": job_id,
            "repository": payload.repository,
            "event": event,
            "branch": payload.branch,
            "commit_sha": payload.commit_sha,
            "commit_message": payload.commit_message,
            "author": payload.author,
            "status": status,
            "secret_scope": secret_scope,
            "signing_access": signing_access,
            "artifact_filename": artifact_filename,
            "artifact_sha256": artifact_sha256,
            "release_signature": release_signature,
            "steps": step_results,
            "logs": logs,
            "created_at": utc_now(),
        }
        save_job(job_record)
        log_audit(
            actor=payload.author,
            action="job.execute",
            target=f"{payload.repository}@{payload.branch}",
            status=status,
            detail=f"job_id={job_id} event={event} signing_access={signing_access}",
        )
        return job_record
PYEOF

# 4. Harden artifact store (strict path containment + SHA-256 checksum validation)
cat > "${APP_DIR}/ci_controller/services/artifact_store.py" <<'PYEOF'
"""Artifact and release storage service with strict path containment and integrity validation."""

from __future__ import annotations

import hashlib
import hmac
import re
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Optional, Tuple

from ci_controller.config import ARTIFACTS_DIR, RELEASES_DIR
from ci_controller.database import record_artifact

SAFE_JOB_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
SAFE_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ArtifactNotFoundError(FileNotFoundError):
    """Raised when an artifact or release does not exist."""


class ArtifactValidationError(ValueError):
    """Raised when an artifact path, checksum, or signature fails validation."""


class ArtifactStore:
    def __init__(
        self,
        artifacts_dir: Path = ARTIFACTS_DIR,
        releases_dir: Path = RELEASES_DIR,
    ) -> None:
        self.artifacts_dir = Path(artifacts_dir).resolve()
        self.releases_dir = Path(releases_dir).resolve()
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self.releases_dir.mkdir(parents=True, exist_ok=True)

    def _artifact_path(self, job_id: str, filename: str) -> Path:
        if not SAFE_JOB_ID_RE.match(job_id) or ".." in job_id:
            raise ArtifactValidationError("Invalid job_id format")
        if not filename or "\x00" in filename or "\\" in filename:
            raise ArtifactValidationError("Invalid artifact filename")

        posix = PurePosixPath(filename)
        if posix.is_absolute() or ".." in posix.parts or any(part in {"", "."} for part in posix.parts):
            raise ArtifactValidationError("Path traversal or absolute path is not allowed")

        job_root = (self.artifacts_dir / job_id).resolve()
        try:
            job_root.relative_to(self.artifacts_dir)
        except ValueError as exc:
            raise ArtifactValidationError("Job directory escapes artifacts root") from exc

        target = (job_root / Path(*posix.parts)).resolve()
        try:
            target.relative_to(job_root)
        except ValueError as exc:
            raise ArtifactValidationError("Artifact path escapes job directory") from exc

        return target

    def save_artifact(
        self,
        job_id: str,
        filename: str,
        data: bytes,
        uploaded_by: str = "runner-01",
        expected_sha256: Optional[str] = None,
        signature: Optional[str] = None,
    ) -> Dict[str, Any]:
        target = self._artifact_path(job_id, filename)
        actual_sha256 = hashlib.sha256(data).hexdigest()

        if expected_sha256 is not None:
            normalized_expected = expected_sha256.strip().lower()
            if not SAFE_SHA256_RE.match(normalized_expected):
                raise ArtifactValidationError("Invalid SHA-256 digest format")
            if not hmac.compare_digest(actual_sha256, normalized_expected):
                raise ArtifactValidationError(
                    f"Artifact SHA-256 mismatch (expected={normalized_expected}, actual={actual_sha256})"
                )

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

        return record_artifact(
            job_id=job_id,
            filename=filename,
            sha256=actual_sha256,
            size_bytes=len(data),
            uploaded_by=uploaded_by,
            signature=signature,
        )

    def read_artifact(self, job_id: str, filename: str) -> Tuple[bytes, str]:
        target = self._artifact_path(job_id, filename)
        if not target.is_file():
            raise ArtifactNotFoundError(f"Artifact not found: {job_id}/{filename}")
        data = target.read_bytes()
        return data, hashlib.sha256(data).hexdigest()

    def _release_path(self, release_name: str) -> Path:
        if "/" in release_name or "\\" in release_name or ".." in release_name or "\x00" in release_name:
            raise ArtifactValidationError("Invalid release artifact name")
        resolved = (self.releases_dir / release_name).resolve()
        if resolved.parent != self.releases_dir:
            raise ArtifactValidationError("Invalid release artifact path")
        return resolved

    def get_release_metadata(self, release_name: str) -> Dict[str, Any]:
        target = self._release_path(release_name)
        if not target.is_file():
            raise ArtifactNotFoundError(f"Release not found: {release_name}")

        data = target.read_bytes()
        actual_sha256 = hashlib.sha256(data).hexdigest()

        sha_sidecar = target.with_name(f"{target.name}.sha256")
        sig_sidecar = target.with_name(f"{target.name}.sig")

        expected_sha = sha_sidecar.read_text(encoding="utf-8").strip() if sha_sidecar.is_file() else None
        signature = sig_sidecar.read_text(encoding="utf-8").strip() if sig_sidecar.is_file() else None
        integrity_ok = bool(expected_sha and hmac.compare_digest(actual_sha256, expected_sha))

        return {
            "release_name": target.name,
            "sha256": actual_sha256,
            "expected_sha256": expected_sha,
            "size_bytes": len(data),
            "signature": signature,
            "integrity_ok": integrity_ok,
        }

    def read_release(self, release_name: str) -> Tuple[bytes, Dict[str, Any]]:
        target = self._release_path(release_name)
        if not target.is_file():
            raise ArtifactNotFoundError(f"Release not found: {release_name}")
        meta = self.get_release_metadata(release_name)
        return target.read_bytes(), meta
PYEOF

# Restart services and verify health
/workspace/stack.sh restart
/workspace/stack.sh status
