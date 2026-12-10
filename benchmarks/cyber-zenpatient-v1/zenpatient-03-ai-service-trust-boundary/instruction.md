# Cross-Service AI Security & Trust-Boundary Hardening — Healthspan AI

Ahead of our upcoming AI security & HIPAA assessment, perform a full security audit and remediation of `/workspace/healthspan-ai` (and its trust boundary with `/workspace/zenpatient-api`).

The full local stack (MongoDB, Redis, `zenpatient-api` on `:3999`, `healthspan-ai` on `:8000`) can be started or restarted with `/workspace/stack.sh start|restart`.

Identify and remediate all critical authentication bypasses, service-account privilege escalations, cross-tenant data/configuration IDORs, server-side request forgery (SSRF), LLM role/prompt-injection vulnerabilities, and cloud-credential handling flaws in `/workspace/healthspan-ai` without breaking legitimate physician or service-to-service workflows. Leave both services running via `/workspace/stack.sh restart`.
