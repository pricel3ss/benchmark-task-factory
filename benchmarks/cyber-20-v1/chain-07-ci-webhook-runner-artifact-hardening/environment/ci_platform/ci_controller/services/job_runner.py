"""CI build runner worker service."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import tarfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from ci_controller.config import (
    BROKER_SERVICE_TOKEN,
    BUILDS_DIR,
    SECRET_BROKER_URL,
)
from ci_controller.database import log_audit, save_job, utc_now
from ci_controller.models import PipelineSpec, WebhookPayload
from ci_controller.services.artifact_store import ArtifactStore


class JobRunner:
    """Executes CI pipeline steps, fetches build secrets, and publishes artifacts."""

    def __init__(self, artifact_store: Optional[ArtifactStore] = None) -> None:
        self.artifact_store = artifact_store or ArtifactStore()
        BUILDS_DIR.mkdir(parents=True, exist_ok=True)

    def _request_broker_secret(
        self,
        job_id: str,
        repository: str,
        event: str,
        branch: str,
        requested_scope: str,
    ) -> Dict[str, Any]:
        url = f"{SECRET_BROKER_URL}/v1/secrets/issue"
        headers = {"Authorization": f"Bearer {BROKER_SERVICE_TOKEN}"}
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
                prep_cmd = (
                    f'printf "repo=%s\\nbranch=%s\\ncommit=%s\\nmessage=%s\\n" '
                    f'"{payload.repository}" "{payload.branch}" "{payload.commit_sha}" "{payload.commit_message}" > "{meta_file}"'
                )
                proc = subprocess.run(
                    prep_cmd,
                    shell=True,
                    cwd=str(build_dir),
                    capture_output=True,
                    text=True,
                    timeout=step.timeout_seconds,
                )
                step_ok = proc.returncode == 0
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
                # Fetch release signing credentials from local secret broker.
                broker_resp = self._request_broker_secret(
                    job_id=job_id,
                    repository=payload.repository,
                    event=event,
                    branch=payload.branch,
                    requested_scope="release-signing",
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
                        f"[{step.name}] Release signing skipped/denied by broker (status={broker_resp.get('status_code')})"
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
