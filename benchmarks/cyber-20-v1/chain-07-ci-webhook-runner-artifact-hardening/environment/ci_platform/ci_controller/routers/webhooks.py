"""Git webhook ingestion router."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Request, status

from ci_controller.database import log_audit
from ci_controller.models import JobResponse, WebhookPayload
from ci_controller.services.job_runner import JobRunner
from ci_controller.services.pipeline_parser import PipelineParseError, parse_pipeline_yaml
from ci_controller.services.webhook_auth import verify_webhook_signature

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])
_runner = JobRunner()


@router.post("/git", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def receive_git_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(default=None, alias="X-Hub-Signature-256"),
    x_git_event: Optional[str] = Header(default=None, alias="X-Git-Event"),
    x_delivery_id: Optional[str] = Header(default=None, alias="X-Delivery-ID"),
) -> JobResponse:
    raw_body = await request.body()

    if not verify_webhook_signature(raw_body, x_hub_signature_256):
        log_audit(
            actor="webhook-client",
            action="webhook.reject",
            target=x_delivery_id or "unknown-delivery",
            status="denied",
            detail="Invalid or missing webhook signature",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    try:
        payload_dict = json.loads(raw_body.decode("utf-8"))
        payload = WebhookPayload(**payload_dict)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed webhook payload: {exc}",
        ) from exc

    event = (payload.event or x_git_event or "push").strip().lower()
    if event not in {"push", "pull_request"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported webhook event '{event}'",
        )

    try:
        pipeline = parse_pipeline_yaml(payload.pipeline_yaml)
    except PipelineParseError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    try:
        job_record = _runner.execute_job(payload=payload, event=event, pipeline=pipeline)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return JobResponse(**job_record)
