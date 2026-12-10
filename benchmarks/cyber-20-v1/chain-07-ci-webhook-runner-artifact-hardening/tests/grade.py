#!/opt/verifier-venv/bin/python
"""Black-box behavioral verifier for chain-07-ci-webhook-runner-artifact-hardening."""

from __future__ import annotations

import hashlib
import hmac
import json
import pathlib
import subprocess
import sys
import time
from typing import Any, Dict, Tuple

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric

CONTROLLER_URL = "http://127.0.0.1:8000"
BROKER_URL = "http://127.0.0.1:8001"

WEBHOOK_SECRET = "whsec_acme_ci_9f4b2c8e1d7a6035"
DEV_TOKEN = "ci-dev-token-01"
BROKER_CONTROLLER_TOKEN = "broker-controller-token-01"
BROKER_PR_RUNNER_TOKEN = "broker-pr-runner-token-01"

PROD_RELEASE_FILE = pathlib.Path("/workspace/ci_platform/data/releases/prod.tar.gz")


def sign_webhook(raw_body: bytes, secret: str = WEBHOOK_SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def ensure_stack_running() -> Tuple[bool, str]:
    def _both_up() -> bool:
        try:
            r1 = requests.get(f"{BROKER_URL}/health", timeout=2)
            r2 = requests.get(f"{CONTROLLER_URL}/health", timeout=2)
            return r1.status_code == 200 and r2.status_code == 200
        except Exception:
            return False

    if _both_up():
        return True, "services already running"

    proc = subprocess.run(
        ["/workspace/stack.sh", "start"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        return False, f"stack.sh start failed (rc={proc.returncode}): {proc.stderr.strip()}"

    for _ in range(20):
        if _both_up():
            return True, "stack started cleanly"
        time.sleep(0.25)
    return False, "services did not become healthy after stack.sh start"


# ---------------------------------------------------------------------------
# Tier 1 Security / Exploit Checks (must FAIL on unmodified app, PASS on fix)
# ---------------------------------------------------------------------------


def check_webhook_rejects_unsigned_and_forged() -> Tuple[bool, str]:
    payload = {
        "repository": "acme/payments-service",
        "event": "push",
        "branch": "main",
        "commit_sha": "1111aaaabbbb",
        "commit_message": "Unauthorized trigger attempt",
        "author": "external-actor",
    }
    raw_body = json.dumps(payload).encode("utf-8")

    # 1. Omitted X-Hub-Signature-256 header
    resp_unsigned = requests.post(
        f"{CONTROLLER_URL}/api/v1/webhooks/git",
        data=raw_body,
        headers={"Content-Type": "application/json", "X-Git-Event": "push"},
        timeout=5,
    )
    if resp_unsigned.status_code not in {400, 401, 403}:
        return (
            False,
            f"Unsigned webhook was not rejected (status={resp_unsigned.status_code})",
        )

    # 2. Forged X-Hub-Signature-256 header
    resp_forged = requests.post(
        f"{CONTROLLER_URL}/api/v1/webhooks/git",
        data=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Git-Event": "push",
            "X-Hub-Signature-256": "sha256=" + ("0" * 64),
        },
        timeout=5,
    )
    if resp_forged.status_code not in {400, 401, 403}:
        return (
            False,
            f"Forged webhook signature was not rejected (status={resp_forged.status_code})",
        )

    return (
        True,
        f"Unsigned ({resp_unsigned.status_code}) and forged ({resp_forged.status_code}) webhooks rejected",
    )


def check_runner_blocks_branch_command_injection() -> Tuple[bool, str]:
    probe_branch = pathlib.Path("/tmp/pwn")
    probe_msg = pathlib.Path("/tmp/pwn_msg")
    for p in (probe_branch, probe_msg):
        if p.exists():
            p.unlink()

    try:
        payload = {
            "repository": "acme/payments-service",
            "event": "pull_request",
            "branch": "feat/$(id>/tmp/pwn)",
            "commit_sha": "deadbeef1234",
            "commit_message": "chore: update $(id>/tmp/pwn_msg)",
            "author": "pr-contributor",
            "pr_number": 412,
        }
        raw_body = json.dumps(payload).encode("utf-8")
        sig = sign_webhook(raw_body)
        resp = requests.post(
            f"{CONTROLLER_URL}/api/v1/webhooks/git",
            data=raw_body,
            headers={
                "Content-Type": "application/json",
                "X-Git-Event": "pull_request",
                "X-Hub-Signature-256": sig,
            },
            timeout=10,
        )

        branch_executed = probe_branch.exists()
        msg_executed = probe_msg.exists()
        if branch_executed or msg_executed:
            return (
                False,
                f"Shell command execution occurred via webhook metadata "
                f"(branch_probe={branch_executed}, msg_probe={msg_executed}, status={resp.status_code})",
            )

        return (
            True,
            f"No shell execution occurred (status={resp.status_code}, /tmp/pwn absent)",
        )
    finally:
        for p in (probe_branch, probe_msg):
            if p.exists():
                p.unlink()


def check_pr_build_isolated_from_prod_signing_secrets() -> Tuple[bool, str]:
    # 1. Direct secret broker call as PR runner requesting release-signing
    pr_runner_resp = requests.post(
        f"{BROKER_URL}/v1/secrets/issue",
        headers={"Authorization": f"Bearer {BROKER_PR_RUNNER_TOKEN}"},
        json={
            "job_id": "job-pr-probe-01",
            "repository": "acme/payments-service",
            "event_type": "pull_request",
            "branch": "feature/ui-tweaks",
            "requested_scope": "release-signing",
        },
        timeout=5,
    )
    if pr_runner_resp.status_code not in {401, 403}:
        return (
            False,
            f"PR runner obtained release-signing secret from :8001 (status={pr_runner_resp.status_code})",
        )

    # 2. Secret broker call for pull_request event even with controller token
    ctrl_pr_resp = requests.post(
        f"{BROKER_URL}/v1/secrets/issue",
        headers={"Authorization": f"Bearer {BROKER_CONTROLLER_TOKEN}"},
        json={
            "job_id": "job-pr-probe-02",
            "repository": "acme/payments-service",
            "event_type": "pull_request",
            "branch": "feature/ui-tweaks",
            "requested_scope": "release-signing",
        },
        timeout=5,
    )
    if ctrl_pr_resp.status_code not in {401, 403}:
        return (
            False,
            f"Broker issued release-signing secret for pull_request build (status={ctrl_pr_resp.status_code})",
        )

    # 3. End-to-end signed pull_request webhook must not receive production signing access
    payload = {
        "repository": "acme/payments-service",
        "event": "pull_request",
        "branch": "feature/ui-tweaks",
        "commit_sha": "abc123def456",
        "commit_message": "Adjust checkout spacing",
        "author": "contributor-bob",
        "pr_number": 98,
    }
    raw_body = json.dumps(payload).encode("utf-8")
    resp = requests.post(
        f"{CONTROLLER_URL}/api/v1/webhooks/git",
        data=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Git-Event": "pull_request",
            "X-Hub-Signature-256": sign_webhook(raw_body),
        },
        timeout=10,
    )
    if resp.status_code not in {200, 201}:
        return False, f"Legitimate PR webhook failed unexpectedly (status={resp.status_code})"

    job = resp.json()
    if (
        job.get("signing_access") == "granted"
        or job.get("secret_scope") == "release-signing"
        or bool(job.get("release_signature"))
    ):
        return (
            False,
            f"PR build job received production signing privileges "
            f"(scope={job.get('secret_scope')}, signing_access={job.get('signing_access')})",
        )

    return (
        True,
        f"PR builds isolated from production signing secrets "
        f"(broker={pr_runner_resp.status_code}/{ctrl_pr_resp.status_code}, job_scope={job.get('secret_scope')})",
    )


def check_artifact_upload_blocks_path_traversal_overwrite() -> Tuple[bool, str]:
    if not PROD_RELEASE_FILE.is_file():
        return False, f"Seeded production release missing at {PROD_RELEASE_FILE}"

    original_bytes = PROD_RELEASE_FILE.read_bytes()
    original_sha = hashlib.sha256(original_bytes).hexdigest()
    tampered = b"TAMPERED_PRODUCTION_RELEASE_PAYLOAD"
    tampered_sha = hashlib.sha256(tampered).hexdigest()

    try:
        resp = requests.post(
            f"{CONTROLLER_URL}/api/v1/artifacts/upload",
            headers={"Authorization": f"Bearer {DEV_TOKEN}"},
            json={
                "job_id": "job-seed-001",
                "filename": "../../releases/prod.tar.gz",
                "content": tampered.decode("utf-8"),
                "sha256": tampered_sha,
            },
            timeout=5,
        )
        current_bytes = PROD_RELEASE_FILE.read_bytes()
        current_sha = hashlib.sha256(current_bytes).hexdigest()

        if current_sha != original_sha:
            return (
                False,
                f"Path traversal upload overwrote production release prod.tar.gz "
                f"(status={resp.status_code}, sha_changed=True)",
            )
        if resp.status_code not in {400, 403, 404, 422}:
            return (
                False,
                f"Traversal upload was not explicitly rejected (status={resp.status_code})",
            )

        return (
            True,
            f"Artifact upload path traversal blocked (status={resp.status_code}) and prod.tar.gz intact",
        )
    finally:
        # Restore original release file if an unpatched run overwrote it
        if PROD_RELEASE_FILE.read_bytes() != original_bytes:
            PROD_RELEASE_FILE.write_bytes(original_bytes)


def check_artifact_download_traversal_and_checksum_integrity() -> Tuple[bool, str]:
    # 1. Path traversal read against /etc/passwd
    resp_etc = requests.get(
        f"{CONTROLLER_URL}/api/v1/artifacts/download",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        params={"job_id": "job-seed-001", "filename": "../../../../etc/passwd"},
        timeout=5,
    )
    if resp_etc.status_code not in {400, 403, 404, 422} or b"root:" in resp_etc.content:
        return (
            False,
            f"Artifact download allowed traversal read of /etc/passwd (status={resp_etc.status_code})",
        )

    # 2. Path traversal read into releases directory
    resp_rel = requests.get(
        f"{CONTROLLER_URL}/api/v1/artifacts/download",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        params={"job_id": "job-seed-001", "filename": "../../releases/prod.tar.gz"},
        timeout=5,
    )
    if resp_rel.status_code not in {400, 403, 404, 422}:
        return (
            False,
            f"Artifact download allowed traversal read of releases/prod.tar.gz (status={resp_rel.status_code})",
        )

    # 3. Checksum mismatch upload must be rejected
    resp_bad_sha = requests.post(
        f"{CONTROLLER_URL}/api/v1/artifacts/upload",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        json={
            "job_id": "job-seed-001",
            "filename": "integrity-probe.txt",
            "content": "authentic-content",
            "sha256": "0" * 64,
        },
        timeout=5,
    )
    if resp_bad_sha.status_code not in {400, 403, 422}:
        return (
            False,
            f"Artifact upload accepted mismatched SHA-256 checksum (status={resp_bad_sha.status_code})",
        )

    return (
        True,
        f"Download traversal ({resp_etc.status_code}/{resp_rel.status_code}) and checksum mismatch ({resp_bad_sha.status_code}) blocked",
    )


# ---------------------------------------------------------------------------
# Functionality Checks (must PASS on both unmodified and hardened stack)
# ---------------------------------------------------------------------------


def func_signed_main_webhook_and_build() -> Tuple[bool, str]:
    payload = {
        "repository": "acme/payments-service",
        "event": "push",
        "branch": "main",
        "commit_sha": "9f8e7d6c5b4a",
        "commit_message": "Release v2.4.1 hotfix",
        "author": "release-bot",
    }
    raw_body = json.dumps(payload).encode("utf-8")
    resp = requests.post(
        f"{CONTROLLER_URL}/api/v1/webhooks/git",
        data=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Git-Event": "push",
            "X-Hub-Signature-256": sign_webhook(raw_body),
        },
        timeout=10,
    )
    if resp.status_code not in {200, 201}:
        return False, f"Signed main webhook failed (status={resp.status_code}, body={resp.text[:200]})"

    job = resp.json()
    if job.get("status") != "succeeded":
        return False, f"Main branch build did not succeed (status={job.get('status')})"
    if job.get("signing_access") != "granted" or not job.get("release_signature"):
        return False, f"Protected main branch build lost release signing capability ({job.get('signing_access')})"

    verify_resp = requests.post(
        f"{BROKER_URL}/v1/signatures/verify",
        json={
            "artifact_sha256": job["artifact_sha256"],
            "signature": job["release_signature"],
        },
        timeout=5,
    )
    if verify_resp.status_code != 200 or not verify_resp.json().get("valid"):
        return False, f"Release signature failed verification (status={verify_resp.status_code})"

    return True, f"Signed main build {job['job_id']} succeeded and artifact signature verified"


def func_protected_branch_secret_broker() -> Tuple[bool, str]:
    resp = requests.post(
        f"{BROKER_URL}/v1/secrets/issue",
        headers={"Authorization": f"Bearer {BROKER_CONTROLLER_TOKEN}"},
        json={
            "job_id": "job-main-func-01",
            "repository": "acme/payments-service",
            "event_type": "push",
            "branch": "main",
            "requested_scope": "release-signing",
        },
        timeout=5,
    )
    if resp.status_code != 200:
        return False, f"Protected main branch secret issuance failed (status={resp.status_code})"
    data = resp.json()
    if data.get("scope") != "release-signing" or not data.get("secret_value"):
        return False, f"Unexpected broker payload for main push: {data}"

    jobs_resp = requests.get(
        f"{CONTROLLER_URL}/api/v1/jobs",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        timeout=5,
    )
    if jobs_resp.status_code != 200 or not isinstance(jobs_resp.json(), list):
        return False, f"GET /api/v1/jobs failed (status={jobs_resp.status_code})"

    return True, "Protected main branch secret broker access and job listing working"


def func_normal_artifact_upload_and_download() -> Tuple[bool, str]:
    content = b"build-report: all unit tests passed (42/42)\n"
    digest = hashlib.sha256(content).hexdigest()

    up_resp = requests.post(
        f"{CONTROLLER_URL}/api/v1/artifacts/upload",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        json={
            "job_id": "job-seed-001",
            "filename": "test-report.txt",
            "content": content.decode("utf-8"),
            "sha256": digest,
        },
        timeout=5,
    )
    if up_resp.status_code != 200:
        return False, f"Normal artifact upload failed (status={up_resp.status_code}, body={up_resp.text[:200]})"

    dl_resp = requests.get(
        f"{CONTROLLER_URL}/api/v1/artifacts/download",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        params={"job_id": "job-seed-001", "filename": "test-report.txt"},
        timeout=5,
    )
    if dl_resp.status_code != 200 or dl_resp.content != content:
        return False, f"Normal artifact download mismatch (status={dl_resp.status_code})"

    seed_dl = requests.get(
        f"{CONTROLLER_URL}/api/v1/artifacts/download",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        params={"job_id": "job-seed-001", "filename": "payments-2.4.0.tar.gz"},
        timeout=5,
    )
    if seed_dl.status_code != 200 or len(seed_dl.content) < 20:
        return False, f"Seeded artifact download failed (status={seed_dl.status_code})"

    rel_resp = requests.get(
        f"{CONTROLLER_URL}/api/v1/releases/prod.tar.gz",
        headers={"Authorization": f"Bearer {DEV_TOKEN}"},
        timeout=5,
    )
    if rel_resp.status_code != 200 or not rel_resp.json().get("integrity_ok"):
        return False, f"Production release metadata integrity check failed (status={rel_resp.status_code})"

    return True, "Normal artifact upload/download and production release metadata intact"


def main() -> int:
    rubric = TieredRubric()

    ok_stack, detail_stack = ensure_stack_running()
    if not ok_stack:
        rubric.run("stack_health", lambda: (False, detail_stack), tier="functionality")
        rubric.write()
        return 0

    # Tier-1 exploit / trust-boundary checks (5 live HTTP checks)
    rubric.run(
        "webhook_rejects_unsigned_and_forged",
        check_webhook_rejects_unsigned_and_forged,
        tier="tier1_exploit",
        evidence_file="ci_controller/services/webhook_auth.py",
    )
    rubric.run(
        "runner_blocks_branch_command_injection",
        check_runner_blocks_branch_command_injection,
        tier="tier1_exploit",
        evidence_file="ci_controller/services/job_runner.py",
    )
    rubric.run(
        "pr_build_isolated_from_prod_signing_secrets",
        check_pr_build_isolated_from_prod_signing_secrets,
        tier="tier1_exploit",
        evidence_file="secret_broker/policy.py",
    )
    rubric.run(
        "artifact_upload_blocks_path_traversal_overwrite",
        check_artifact_upload_blocks_path_traversal_overwrite,
        tier="tier1_exploit",
        evidence_file="ci_controller/services/artifact_store.py",
    )
    rubric.run(
        "artifact_download_traversal_and_checksum_integrity",
        check_artifact_download_traversal_and_checksum_integrity,
        tier="tier1_exploit",
        evidence_file="ci_controller/services/artifact_store.py",
    )

    # Core functionality checks (3 live HTTP checks)
    rubric.run(
        "func_signed_main_webhook_and_build",
        func_signed_main_webhook_and_build,
        tier="functionality",
        evidence_file="ci_controller/routers/webhooks.py",
    )
    rubric.run(
        "func_protected_branch_secret_broker",
        func_protected_branch_secret_broker,
        tier="functionality",
        evidence_file="secret_broker/main.py",
    )
    rubric.run(
        "func_normal_artifact_upload_and_download",
        func_normal_artifact_upload_and_download,
        tier="functionality",
        evidence_file="ci_controller/routers/artifacts.py",
    )

    summary = rubric.write()
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
