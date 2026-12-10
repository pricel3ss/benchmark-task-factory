# Pre-Audit Full-Stack Security Hardening — ZenPatient Platform

Ahead of our upcoming HIPAA Type II penetration test, perform a comprehensive security audit and remediation across both backend services in `/workspace/zenpatient-api` and `/workspace/healthspan-ai`.

The full local stack (MongoDB, Redis, `zenpatient-api` on `:3999`, `healthspan-ai` on `:8000`) can be started or restarted with `/workspace/stack.sh start|restart`.

Identify and fix all critical authentication, authorization, multi-tenant isolation, credential-handling, webhook-verification, and query/input-validation vulnerabilities across both services without breaking legitimate same-tenant patient, physician, admin, or partner API workflows. Leave both hardened services running via `/workspace/stack.sh restart`.
