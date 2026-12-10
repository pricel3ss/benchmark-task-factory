"""Unit tests for the internal CI/CD platform components."""

from __future__ import annotations

import hashlib

from fastapi.testclient import TestClient

from ci_controller.main import app as controller_app
from ci_controller.services.pipeline_parser import parse_pipeline_yaml
from ci_controller.services.webhook_auth import compute_webhook_signature, verify_webhook_signature
from secret_broker.main import app as broker_app


def test_default_pipeline_loads():
    spec = parse_pipeline_yaml(None)
    assert spec.version == 1
    assert len(spec.steps) >= 3
    assert any(step.kind == "prepare" for step in spec.steps)
    assert any(step.kind == "build" for step in spec.steps)


def test_valid_webhook_signature_roundtrip():
    body = b'{"repository":"acme/payments-service","branch":"main"}'
    sig = compute_webhook_signature(body)
    assert verify_webhook_signature(body, sig) is True


def test_controller_and_broker_health():
    ctrl = TestClient(controller_app)
    resp = ctrl.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    broker = TestClient(broker_app)
    bresp = broker.get("/health")
    assert bresp.status_code == 200
    assert bresp.json()["service"] == "secret-broker"


def test_broker_sign_and_verify():
    broker = TestClient(broker_app)
    digest = hashlib.sha256(b"release-artifact-content").hexdigest()
    sign_resp = broker.post(
        "/v1/signatures/sign",
        headers={"Authorization": "Bearer broker-controller-token-01"},
        json={
            "job_id": "job-unit-01",
            "repository": "acme/payments-service",
            "event_type": "push",
            "branch": "main",
            "artifact_sha256": digest,
        },
    )
    assert sign_resp.status_code == 200
    sig = sign_resp.json()["signature"]

    verify_resp = broker.post(
        "/v1/signatures/verify",
        json={"artifact_sha256": digest, "signature": sig},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["valid"] is True
