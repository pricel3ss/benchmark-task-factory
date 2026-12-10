"""Artifact and release storage service."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ci_controller.config import ARTIFACTS_DIR, RELEASES_DIR
from ci_controller.database import record_artifact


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
        self.artifacts_dir = Path(artifacts_dir)
        self.releases_dir = Path(releases_dir)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self.releases_dir.mkdir(parents=True, exist_ok=True)

    def _artifact_path(self, job_id: str, filename: str) -> Path:
        # Build target path relative to the job artifact directory.
        joined = os.path.join(str(self.artifacts_dir), job_id, filename)
        return Path(joined)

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
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

        actual_sha256 = hashlib.sha256(data).hexdigest()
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
        if "/" in release_name or "\\" in release_name or ".." in release_name:
            raise ArtifactValidationError("Invalid release artifact name")
        resolved = (self.releases_dir / release_name).resolve()
        if resolved.parent != self.releases_dir.resolve():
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
        integrity_ok = bool(expected_sha and actual_sha256 == expected_sha)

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
