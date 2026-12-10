# Production Staff-Role Account Triage Audit

A production database query on **2026-10-20** identified four non-company external accounts currently holding staff roles. Following a suspected self-service privilege-escalation vulnerability, your job is to triage all four accounts so the response team knows which accounts have confirmed self-escalation evidence and which accounts require staff confirmation before taking disruptive action.

Evidence is mounted under `/workspace/evidence/`:
- `/workspace/evidence/logs/production-staff-accounts-2026-10-20.csv` — Production query output of the 4 external accounts holding staff roles.
- `/workspace/evidence/logs/db-analytics-events.jsonl` — Application database event log.
- `/workspace/evidence/logs/api-gateway-requests-2026-10-02-part1.jsonl` — API gateway request log (JSONL).
- `/workspace/evidence/code/` — Relevant Go authorization & resolver code excerpts.

## Deliverable

Audit all four accounts in `production-staff-accounts-2026-10-20.csv` and write your findings to `/workspace/output.json` using the exact JSON structure below.

```json
{
  "account_triage": [
    {
      "user_id": null,
      "classification": null,
      "has_db_role_change_event": null,
      "escalation_vector": null,
      "escalation_request_id": null,
      "has_uppercase_role_casing_anomaly": null,
      "unrecognized_roles": []
    }
  ]
}
```

### Field Definitions
- `account_triage`: Include exactly one entry per account in `production-staff-accounts-2026-10-20.csv`.
  - `classification`: Must be `"confirmed_self_escalated"` (when corroborated by database role-change events and API gateway request evidence) or `"requires_staff_confirmation"` (when no self-escalation event exists in the logs and the account holds lowercase staff roles requiring manual verification).
  - `has_db_role_change_event`: `true` if a `USER_CREATED` or `USER_UPDATED` event in `db-analytics-events.jsonl` records this account acquiring a staff role; otherwise `false`.
  - `escalation_vector`: `"createUser"`, `"updateUser"`, or `null` if no self-escalation event exists in the logs.
  - `escalation_request_id`: The correlated HTTP 200 `POST /query` `request_id` for the first event granting a recognized staff role, or `null` if none.
  - `has_uppercase_role_casing_anomaly`: `true` if any role held by the account in the production CSV contains uppercase characters (unlike standard lowercase role storage); otherwise `false`.
  - `unrecognized_roles`: List of any roles held by the account in the production CSV that are neither customer roles (`buyer`, `owner`) nor recognized by `IsStaff()` in `/workspace/evidence/code/graph/model/auth/user_claims.go`.
