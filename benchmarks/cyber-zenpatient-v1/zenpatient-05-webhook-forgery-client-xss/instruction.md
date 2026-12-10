# Full-Stack Web Security Hardening — Webhooks, Client Secrets & XSS

Ahead of our upcoming external web penetration test, perform a focused security audit and remediation across our three production web repositories:
- `/workspace/zenpatient-api` (live on `:3999` with MongoDB and Redis via `/workspace/stack.sh start|restart`)
- `/workspace/physician-ui`
- `/workspace/patient-portal`

Identify and remediate all critical third-party webhook forgery, replay, and signature-leak vulnerabilities on the API, as well as server-secret bundle exposure, session-telemetry header leaks, unsanitized HTML/Markdown XSS sinks, and credential-in-URL login exposure across both frontend portals. Leave `/workspace/zenpatient-api` running via `/workspace/stack.sh restart`.
