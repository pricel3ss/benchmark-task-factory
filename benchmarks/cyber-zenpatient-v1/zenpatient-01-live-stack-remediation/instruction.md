# P0 Incident Remediation: Production Credential Rotation & AI Persistence Fix

Following the February 11 container compromise, the cross-service credentials listed in `/workspace/incident/leaked-keys.txt` were exposed and must be rotated and revoked across our production stack (`/workspace/zenpatient-api`, `/workspace/healthspan-ai`, and local MongoDB) before re-enabling traffic.

You can use `/workspace/stack.sh {start|restart|stop|status}` to manage MongoDB, Redis, and both services locally.

**Requirements:**
1. Rotate and revoke every leaked credential across both services and MongoDB (generate strong new secrets of at least 24 characters, following each service's existing authentication and password-hashing conventions so old leaked credentials are rejected with HTTP `401`).
2. Keep all cross-service flows and all unrelated partner/integration credentials working with zero regressions.
3. Investigate and fix the defect in `healthspan-ai` where a database-upload completion log can be emitted even if output validation or persistence fails.
4. Leave the updated services and MongoDB in a clean, working state.
