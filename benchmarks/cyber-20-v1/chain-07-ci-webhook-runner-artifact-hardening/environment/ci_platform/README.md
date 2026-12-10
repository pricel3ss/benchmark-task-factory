# Acme Internal CI/CD Platform

Internal continuous integration, build orchestration, artifact storage, and release signing service.

## Architecture

- **CI Controller (`:8000`)** — Receives Git webhooks, parses YAML pipelines, orchestrates job execution, enforces API RBAC, and serves build/release artifacts.
- **Build Runner (`ci_controller/services/job_runner.py`)** — Executes pipeline build steps in isolated build directories and publishes artifacts.
- **Artifact Store (`ci_controller/services/artifact_store.py`)** — Stores per-job build outputs under `data/artifacts/<job_id>/` and signed production releases under `data/releases/`.
- **Secret Broker (`:8001`, `secret_broker/`)** — Issues scoped build/signing credentials and signs/verifies release checksums.

## Local Operations

Manage services with the workspace helper script:

```bash
/workspace/stack.sh start
/workspace/stack.sh status
/workspace/stack.sh restart
```

## Health Checks

- Controller: `GET http://127.0.0.1:8000/health`
- Secret Broker: `GET http://127.0.0.1:8001/health`

## Key Endpoints

- `POST /api/v1/webhooks/git` — Git push / pull_request webhook receiver
- `GET /api/v1/jobs` — List executed CI jobs
- `GET /api/v1/jobs/{job_id}` — Inspect job metadata and step output
- `POST /api/v1/artifacts/upload` — Upload build artifact
- `GET /api/v1/artifacts/download?job_id=...&filename=...` — Download build artifact
- `GET /api/v1/releases/{release_name}` — Fetch production release metadata
- `POST http://127.0.0.1:8001/v1/secrets/issue` — Request scoped build or signing secret
- `POST http://127.0.0.1:8001/v1/signatures/sign` — Sign an artifact SHA-256 digest
- `POST http://127.0.0.1:8001/v1/signatures/verify` — Verify an artifact signature
