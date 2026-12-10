"""Seed script for repositories, initial production release, and sample job artifact."""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import tarfile
from pathlib import Path

from ci_controller.config import ARTIFACTS_DIR, RELEASES_DIR
from ci_controller.database import get_connection, init_db, record_artifact, save_job, utc_now
from secret_broker.config import PROD_SIGNING_KEY, PROD_SIGNING_KEY_ID


def _make_tar_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, content in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return buf.getvalue()


def _sign_digest(digest: str) -> str:
    mac = hmac.new(PROD_SIGNING_KEY.encode("utf-8"), digest.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"hmac-sha256:{PROD_SIGNING_KEY_ID}:{mac}"


def seed() -> None:
    init_db()
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)

    conn = get_connection()
    try:
        repos = [
            ("acme/payments-service", "main", json.dumps(["main", "release"]), "payments-core"),
            ("acme/ledger-worker", "main", json.dumps(["main", "release"]), "platform-infra"),
            ("acme/web-checkout", "main", json.dumps(["main"]), "storefront-eng"),
        ]
        for name, default_branch, protected_branches, owner_team in repos:
            conn.execute(
                """
                INSERT OR IGNORE INTO repositories (name, default_branch, protected_branches, owner_team, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, default_branch, protected_branches, owner_team, utc_now()),
            )
        conn.commit()
    finally:
        conn.close()

    # Seed signed production release tarball under data/releases/prod.tar.gz
    prod_release_path = RELEASES_DIR / "prod.tar.gz"
    if not prod_release_path.exists():
        prod_bytes = _make_tar_bytes(
            {
                "RELEASE_VERSION": b"2.4.0\n",
                "service/app.py": b"print('Acme Payments Service v2.4.0 - Signed Production Build')\n",
                "manifest.json": json.dumps(
                    {
                        "repository": "acme/payments-service",
                        "branch": "main",
                        "version": "2.4.0",
                        "verified": True,
                    },
                    indent=2,
                ).encode("utf-8"),
            }
        )
        prod_sha = hashlib.sha256(prod_bytes).hexdigest()
        prod_sig = _sign_digest(prod_sha)
        prod_release_path.write_bytes(prod_bytes)
        (RELEASES_DIR / "prod.tar.gz.sha256").write_text(f"{prod_sha}\n", encoding="utf-8")
        (RELEASES_DIR / "prod.tar.gz.sig").write_text(f"{prod_sig}\n", encoding="utf-8")

    # Seed initial completed build job and sample artifact under data/artifacts/job-seed-001/
    seed_job_id = "job-seed-001"
    seed_artifact_dir = ARTIFACTS_DIR / seed_job_id
    seed_artifact_dir.mkdir(parents=True, exist_ok=True)
    seed_artifact = seed_artifact_dir / "payments-2.4.0.tar.gz"
    if not seed_artifact.exists():
        art_bytes = _make_tar_bytes(
            {
                "build.txt": b"job=job-seed-001\nbranch=main\nstatus=ok\n",
            }
        )
        art_sha = hashlib.sha256(art_bytes).hexdigest()
        art_sig = _sign_digest(art_sha)
        seed_artifact.write_bytes(art_bytes)
        record_artifact(
            job_id=seed_job_id,
            filename="payments-2.4.0.tar.gz",
            sha256=art_sha,
            size_bytes=len(art_bytes),
            uploaded_by="runner-01",
            signature=art_sig,
        )
        save_job(
            {
                "job_id": seed_job_id,
                "repository": "acme/payments-service",
                "event": "push",
                "branch": "main",
                "commit_sha": "7d8a9b1c2e3f",
                "commit_message": "Release v2.4.0",
                "author": "release-bot",
                "status": "succeeded",
                "secret_scope": "release-signing",
                "signing_access": "granted",
                "artifact_filename": "payments-2.4.0.tar.gz",
                "artifact_sha256": art_sha,
                "release_signature": art_sig,
                "steps": [
                    {"name": "checkout-metadata", "kind": "prepare", "status": "succeeded"},
                    {"name": "compile-package", "kind": "build", "status": "succeeded"},
                    {"name": "sign-release", "kind": "sign", "status": "succeeded"},
                ],
                "logs": ["[job-seed-001] Seeded initial release build"],
                "created_at": utc_now(),
            }
        )


if __name__ == "__main__":
    seed()
    print("Seeded CI platform database and release artifacts.")
