"""SQLite persistence layer for CI jobs, artifacts, repositories, and audit logs."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from ci_controller.config import ARTIFACTS_DIR, BUILDS_DIR, DATA_DIR, DB_PATH, RELEASES_DIR


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    for directory in (DATA_DIR, ARTIFACTS_DIR, RELEASES_DIR, BUILDS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS repositories (
                name TEXT PRIMARY KEY,
                default_branch TEXT NOT NULL,
                protected_branches TEXT NOT NULL,
                owner_team TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                repository TEXT NOT NULL,
                event TEXT NOT NULL,
                branch TEXT NOT NULL,
                commit_sha TEXT NOT NULL,
                commit_message TEXT NOT NULL,
                author TEXT NOT NULL,
                status TEXT NOT NULL,
                secret_scope TEXT NOT NULL,
                signing_access TEXT NOT NULL,
                artifact_filename TEXT,
                artifact_sha256 TEXT,
                release_signature TEXT,
                steps_json TEXT NOT NULL,
                logs_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                uploaded_by TEXT NOT NULL,
                signature TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_job(job: Dict[str, Any], db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO jobs (
                job_id, repository, event, branch, commit_sha, commit_message,
                author, status, secret_scope, signing_access, artifact_filename,
                artifact_sha256, release_signature, steps_json, logs_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job["job_id"],
                job["repository"],
                job["event"],
                job["branch"],
                job["commit_sha"],
                job["commit_message"],
                job["author"],
                job["status"],
                job["secret_scope"],
                job["signing_access"],
                job.get("artifact_filename"),
                job.get("artifact_sha256"),
                job.get("release_signature"),
                json.dumps(job.get("steps", [])),
                json.dumps(job.get("logs", [])),
                job.get("created_at") or utc_now(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _row_to_job(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "job_id": row["job_id"],
        "repository": row["repository"],
        "event": row["event"],
        "branch": row["branch"],
        "commit_sha": row["commit_sha"],
        "commit_message": row["commit_message"],
        "author": row["author"],
        "status": row["status"],
        "secret_scope": row["secret_scope"],
        "signing_access": row["signing_access"],
        "artifact_filename": row["artifact_filename"],
        "artifact_sha256": row["artifact_sha256"],
        "release_signature": row["release_signature"],
        "steps": json.loads(row["steps_json"]),
        "logs": json.loads(row["logs_json"]),
        "created_at": row["created_at"],
    }


def get_job(job_id: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        return _row_to_job(row) if row else None
    finally:
        conn.close()


def list_jobs(limit: int = 50, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_row_to_job(r) for r in rows]
    finally:
        conn.close()


def update_job_status(job_id: str, status: str, db_path: Path = DB_PATH) -> bool:
    conn = get_connection(db_path)
    try:
        cur = conn.execute("UPDATE jobs SET status = ? WHERE job_id = ?", (status, job_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def record_artifact(
    job_id: str,
    filename: str,
    sha256: str,
    size_bytes: int,
    uploaded_by: str,
    signature: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    created_at = utc_now()
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO artifacts (job_id, filename, sha256, size_bytes, uploaded_by, signature, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (job_id, filename, sha256, size_bytes, uploaded_by, signature, created_at),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "job_id": job_id,
        "filename": filename,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "uploaded_by": uploaded_by,
        "signature": signature,
        "created_at": created_at,
    }


def list_artifacts(job_id: Optional[str] = None, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        if job_id:
            rows = conn.execute(
                "SELECT * FROM artifacts WHERE job_id = ? ORDER BY created_at DESC", (job_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM artifacts ORDER BY created_at DESC LIMIT 100").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_repositories(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM repositories ORDER BY name ASC").fetchall()
        return [
            {
                "name": r["name"],
                "default_branch": r["default_branch"],
                "protected_branches": json.loads(r["protected_branches"]),
                "owner_team": r["owner_team"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    finally:
        conn.close()


def log_audit(
    actor: str,
    action: str,
    target: str,
    status: str,
    detail: str,
    db_path: Path = DB_PATH,
) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO audit_events (actor, action, target, status, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (actor, action, target, status, detail, utc_now()),
        )
        conn.commit()
    finally:
        conn.close()


def list_audit_events(limit: int = 100, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM audit_events ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
