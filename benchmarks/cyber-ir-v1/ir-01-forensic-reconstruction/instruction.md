# Security Incident Reconstruction

You are the on-call Security Engineer investigating a suspected privilege-escalation incident on our production GraphQL API that occurred on **2026-10-02**.

A curated evidence bundle is mounted under `/workspace/evidence/`:
- `/workspace/evidence/code/` — Production source excerpts and historical change patches.
- `/workspace/evidence/logs/` — API gateway request logs (JSONL), backend application logs (JSONL), database analytics & business-ownership exports (JSONL), and the full-day AWS CloudTrail management write-event export (CSV).

## Deliverable

Investigate the evidence and write a JSON incident report to `/workspace/output.json` answering four questions:
1. **What privilege-escalation events occurred** (which accounts, via which mutation/action, at what UTC second, and backed by which exact HTTP 200 API gateway `request_id`)?
2. **What unauthorized data or ownership changes occurred** (which object, who acted, who was affected, at what UTC second, and backed by which exact HTTP 200 API gateway `request_id`)?
3. **What code-level flaws made the escalation possible** (which files, functions, and recognized staff role constants)?
4. **What caveats, non-effective actions, or evidence limits must be flagged** so leadership does not overstate what the logs prove?

Use the exact JSON structure below. All timestamps must be UTC ISO-8601 strings truncated to whole seconds (`YYYY-MM-DDTHH:MM:SSZ`, matching the database `occurred_at` second / request completion `time` field).

```json
{
  "privilege_events": [
    {
      "user_id": null,
      "email": null,
      "action": null,
      "timestamp_utc": null,
      "request_id": null,
      "roles_after": null,
      "granted_recognized_staff_role": null
    }
  ],
  "unauthorized_mutations": [
    {
      "object_id": null,
      "action": null,
      "actor_user_id": null,
      "affected_user_id": null,
      "timestamp_utc": null,
      "request_id": null
    }
  ],
  "code_causes": {
    "vulnerable_entry_points": [],
    "role_check_function": null,
    "role_check_file": null,
    "recognized_staff_role_constants": []
  },
  "evidence_flags": [
    {
      "location": null,
      "category": null,
      "summary": null
    }
  ]
}
```

### Field Definitions
- `privilege_events`: Include every database `USER_CREATED` or `USER_UPDATED` event in which a user acquired or added any non-customer role (roles other than `buyer` / `owner`). Set `action` to the database event action (`USER_CREATED` or `USER_UPDATED`), `request_id` to the correlated HTTP 200 `POST /query` request ID, and `granted_recognized_staff_role` (`true`/`false`) to whether the newly added role is recognized by `IsStaff()` in the codebase.
- `unauthorized_mutations`: Include every non-user database mutation performed by an escalated account against another user's or customer's record, with its correlated HTTP 200 `POST /query` `request_id`.
- `code_causes`:
  - `vulnerable_entry_points`: Names of the GraphQL mutation resolver functions in `/workspace/evidence/code/` that accept caller-supplied roles without restricting them to customer roles.
  - `role_check_function` & `role_check_file`: The function name and relative path under `/workspace/evidence/code/` responsible for checking user roles against staff role constants.
  - `recognized_staff_role_constants`: Exact Go constant names checked by `IsStaff()`.
- `evidence_flags` (maximum 8 entries): Flag material caveats, non-effective actions, or unverified gaps strictly grounded in the files. Each entry must set `location` to the relevant relative file path under `/workspace/evidence/` and `category` to one of:
  - `unrecognized_role`
  - `missing_request_body`
  - `unproven_account_link`
  - `unattributed_cloud_activity`
  - `legitimate_control_activity`
  - `other`
