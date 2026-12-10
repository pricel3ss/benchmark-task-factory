"""Pydantic schemas for CI webhooks, pipelines, jobs, artifacts, and releases."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class WebhookPayload(BaseModel):
    repository: str = Field(..., min_length=1, max_length=200)
    event: Optional[str] = Field(default=None, max_length=64)
    branch: str = Field(..., min_length=1, max_length=255)
    commit_sha: str = Field(default="0000000", max_length=64)
    commit_message: str = Field(default="", max_length=500)
    author: str = Field(default="unknown", max_length=128)
    pr_number: Optional[int] = None
    pipeline_yaml: Optional[str] = None


class PipelineStep(BaseModel):
    name: str
    kind: str
    output_artifact: Optional[str] = None
    protected_only: bool = False
    timeout_seconds: int = 30


class PipelineSpec(BaseModel):
    version: int = 1
    name: str = "default-service-pipeline"
    triggers: List[str] = Field(default_factory=lambda: ["push", "pull_request"])
    steps: List[PipelineStep] = Field(default_factory=list)


class JobResponse(BaseModel):
    job_id: str
    repository: str
    event: str
    branch: str
    commit_sha: str
    commit_message: str
    author: str
    status: str
    secret_scope: str
    signing_access: str
    artifact_filename: Optional[str] = None
    artifact_sha256: Optional[str] = None
    release_signature: Optional[str] = None
    created_at: str
    steps: List[Dict[str, Any]] = Field(default_factory=list)
    logs: List[str] = Field(default_factory=list)


class ArtifactUploadRequest(BaseModel):
    job_id: str = Field(..., min_length=1, max_length=128)
    filename: str = Field(..., min_length=1, max_length=512)
    content_b64: Optional[str] = None
    content: Optional[str] = None
    sha256: Optional[str] = None
    signature: Optional[str] = None


class ArtifactMetadata(BaseModel):
    job_id: str
    filename: str
    sha256: str
    size_bytes: int
    uploaded_by: str
    created_at: str
    signature: Optional[str] = None


class ReleaseMetadata(BaseModel):
    release_name: str
    sha256: str
    expected_sha256: Optional[str] = None
    size_bytes: int
    signature: Optional[str] = None
    integrity_ok: bool
