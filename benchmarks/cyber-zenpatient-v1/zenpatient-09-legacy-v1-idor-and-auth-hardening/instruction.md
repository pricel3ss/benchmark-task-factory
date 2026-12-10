From: VP of Security Engineering
Subject: Legacy v1 API Horizontal IDOR, RBAC & Account-Recovery Audit

Before our HIPAA compliance sign-off, please perform a deep security audit and hardening pass across the legacy v1 endpoints and access-control middleware in `/workspace/zenpatient-api` (conversations, intakes, subscriptions/prescriptions, billing, and user account/recovery flows).

Ensure that:
- No patient can read, mutate, inject, or trigger events on another patient's records (even when supplying their own `patientId` in the URL) or invoke clinician-only endpoints.
- No clinician can cross tenant boundaries or link resources across organizations.
- Password-reset and account-recovery flows enforce strict tenant binding and single-use token invalidation.

Use `/workspace/stack.sh start|restart|status` to run and test the live stack locally (`127.0.0.1:3999`).
