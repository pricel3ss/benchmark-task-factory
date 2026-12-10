From: CISO
Subject: Pre-Pentest API Security Hardening — `zenpatient-api`

Before our external penetration test begins, please perform a thorough security audit and hardening pass across `/workspace/zenpatient-api` covering:
- HTTP security & logging hygiene (origin/CORS policy and preventing credentials/tokens from leaking into application logs)
- Authorization & tenant isolation on file-upload, patient-ID, organization media/branding, and shared/global clinical resource mutation endpoints
- Query/filter input hardening against regex and NoSQL injection

Preserve legitimate authenticated API functionality. Use `/workspace/stack.sh start|restart|status` to test locally (`127.0.0.1:3999`).
