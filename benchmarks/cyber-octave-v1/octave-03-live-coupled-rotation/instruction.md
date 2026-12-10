# Post-Breach Live Credential Rotation & Service Remediation

Following a container compromise on `2026-02-11`, you must remediate the local three-service stack under `/workspace/` (`services/zapi`, `services/hai`, `services/gogo`) before it returns to production.

Raw incident artifacts are under `/workspace/handoff/`. A helper script `/workspace/scripts/run_stack.sh` is available to start and stop the stack locally while you test.

## Objectives

1. **Rotate and revoke every credential exposed in the breach:**
   - Inspect `/workspace/handoff/`, the service codebases, configuration files, and local databases to identify all compromised credentials and their couplings across services.
   - Rotate every compromised credential (use newly generated random secrets of at least 24 characters for internally managed keys, and follow any vendor-provided rotation handoff for external integrations).
   - Follow each service's existing credential-storage conventions (e.g., password hashing) and revoke all old compromised credentials so they are rejected with HTTP `401`.
2. **Preserve all production flows and unrelated integrations:**
   - Every rotated service integration must work end-to-end with HTTP `200` when the stack is started fresh.
   - Do **not** break, rotate, or alter unrelated integrations, partner keys, staging credentials, or patient records.
3. **Fix false-positive persistence logging in the AI service:**
   - Audit the AI service's message-upload path for any defect where a database-upload success log can fire even when validation or persistence fails, and fix it so the success log only fires after validation and database updates succeed.
4. **Write a secret-free closeout report** to `/workspace/rotation_report.json` matching the schema below (never write plaintext rotated secrets into this file):

```json
{
  "rotated_services": [],
  "revoked_old_key_ids": [],
  "preserved_untouched_keys": [],
  "logging_bug_fixed_file": null
}
```

## Verification
In a separate verifier container, all three services will be started fresh against your modified files and databases and tested end-to-end with live HTTP requests covering old-credential rejection, rotated integration flows, untouched partner/staging non-regression, storage hygiene, and failure/success logging behavior.
