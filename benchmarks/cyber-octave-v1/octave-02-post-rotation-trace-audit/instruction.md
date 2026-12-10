# Post-Rotation Microservice Verification Audit

Following a production breach, engineering rotated credentials on **2026-02-13** across our backend API (`ZAPI`), AI service (`HAI`), and pharmacy fulfillment integration (`GoGoMeds`), and retained 8 days of service telemetry (`2026-02-13` through `2026-02-20`).

Evidence is mounted under `/workspace/evidence/`:
- `/workspace/evidence/slack/feb13-rotation-messages.jsonl` — Engineering Slack messages from 2026-02-13 coordinating the credential rotations.
- `/workspace/evidence/logs/` — Six gzipped CloudWatch NDJSON exports (~190k events) covering auth checks, internal patient-summary calls, AI service execution, backend AI errors, and GoGoMeds integration traffic.
- `/workspace/evidence/code/` — Relevant source files from both services (`healthspan-ai` and `zenpatient-api`).

## Deliverable

Audit whether post-rotation operation is actually corroborated by the logs and code, and write your verification report to `/workspace/output.json` matching the exact JSON structure below. All timestamps must be UTC ISO-8601 strings truncated to whole seconds (`YYYY-MM-DDTHH:MM:SSZ`).

```json
{
  "cutover_timestamps_from_slack": {
    "hai_rotation_reported_utc": null,
    "gogo_cutover_confirmed_utc": null
  },
  "post_cutover_patient_summary": {
    "http_200_count": null,
    "joined_auth_success_by_trace_id_count": null,
    "first_post_cutover_success_utc": null
  },
  "post_cutover_gogo": {
    "login_success_count": null,
    "first_login_success_utc": null,
    "warning_or_error_count": null
  },
  "post_cutover_hai_errors": {
    "hai_exception_count": null,
    "hai_exception_type": null,
    "hai_exception_function": null,
    "api_side_hai_error_count": null
  },
  "verification_caveats": [
    {
      "location": null,
      "category": null,
      "summary": null
    }
  ]
}
```

### Field Notes
- `cutover_timestamps_from_slack`: Extract the exact UTC second when engineering reported the HAI rotation complete and when engineering confirmed the GoGoMeds cutover complete in `feb13-rotation-messages.jsonl`. All post-cutover counts must filter strictly at or after the corresponding service's exact Slack cutover timestamp (`>= cutover_ms`).
- `post_cutover_patient_summary`: Count post-cutover HTTP 200 requests to the internal patient-summary endpoint in `api-patient-summary.ndjson.gz`, how many join by exact `traceId` to a post-cutover auth-success event in `api-auth-success.ndjson.gz`, and the earliest post-cutover success UTC second.
- `post_cutover_gogo`: Count post-cutover GoGoMeds login-success records in `api-gogo-login.ndjson.gz`, the earliest post-cutover login-success UTC second, and the count of post-cutover warning/error-level records in `api-gogo.ndjson.gz`.
- `post_cutover_hai_errors`: Report the count, exception class name, and function name of post-cutover exceptions recorded in `hai-all.ndjson.gz`, plus the count of post-cutover backend AI error records in `api-hai-errors.ndjson.gz`.
- `verification_caveats` (maximum 6 entries): Flag material caveats grounded in the Slack threads, logs, or source code that limit what this evidence proves. Set `location` to the relevant relative file path under `/workspace/evidence/` and `category` to one of:
  - `log_emitted_before_db_write`
  - `reverse_key_not_rotated_on_feb13`
  - `credential_version_unproven`
  - `non_auth_runtime_errors_present`
  - `other`
