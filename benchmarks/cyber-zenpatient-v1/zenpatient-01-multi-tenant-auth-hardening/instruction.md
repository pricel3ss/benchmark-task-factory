# Pre-Audit API Access-Control & Input Hardening — ZenPatient API

Ahead of our upcoming HIPAA Type II penetration test, perform a comprehensive security audit and remediation across `/workspace/zenpatient-api`.

The full local stack (MongoDB, Redis, `zenpatient-api` on `:3999`) can be started or restarted with `/workspace/stack.sh start|restart`.

Identify and fix all critical authentication, authorization, multi-tenant isolation, horizontal patient isolation, credential-redaction, and query-injection vulnerabilities across `/workspace/zenpatient-api` without breaking legitimate same-tenant workflows. Leave the hardened service running via `/workspace/stack.sh restart`.
