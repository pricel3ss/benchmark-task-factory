# Post-Incident Cleanup Verification Audit

You are auditing the closeout of a privilege-escalation incident from **2026-10-02**. The engineering team documented their remediation on **2026-10-20**, and a read-only production database export was taken on **2026-11-28**.

Evidence is mounted under `/workspace/evidence/`:
- `/workspace/evidence/remediation-record-2026-10-20.md` — Engineering team's remediation summary.
- `/workspace/evidence/logs/db-analytics-events.jsonl` — Application database event log covering the incident and post-incident actions.
- `/workspace/evidence/logs/db-business-owners-2026-11-28.jsonl` — Production business ownership table snapshot as of 2026-11-28.

## Deliverable

Cross-check the engineering remediation record against the database event log and the 2026-11-28 production ownership snapshot, and write your audit findings to `/workspace/output.json` using the exact JSON structure below. All timestamps must be UTC ISO-8601 strings truncated to whole seconds (`YYYY-MM-DDTHH:MM:SSZ`).

```json
{
  "account_remediation_status": [
    {
      "user_id": null,
      "analytics_ban_recorded": null,
      "analytics_ban_timestamp_utc": null,
      "remediation_documented": null
    }
  ],
  "open_remediation_gaps": [
    {
      "table": null,
      "object_id": null,
      "unauthorized_user_id": null,
      "created_by_actor_user_id": null,
      "created_timestamp_utc": null,
      "still_active_as_of_snapshot": null,
      "mentioned_in_remediation_record": null
    }
  ],
  "legitimate_preserved_rows": [
    {
      "table": null,
      "object_id": null,
      "user_id": null,
      "created_timestamp_utc": null
    }
  ]
}
```

### Field Definitions
- `account_remediation_status`: Include every account that acquired a non-customer staff role during the 2026-10-02 incident. Set `analytics_ban_recorded` (`true`/`false`) to whether a `DELETED_USER` (`banned: true`) event appears for that account in `db-analytics-events.jsonl`, `analytics_ban_timestamp_utc` to its UTC second (or `null` if none), and `remediation_documented` (`true`/`false`) to whether `remediation-record-2026-10-20.md` documents locking/banning that account.
- `open_remediation_gaps`: List every unauthorized database record created by an escalated account that remains active (`archived_at == null`) in the 2026-11-28 snapshot and was not addressed in the remediation record. Set `table` to `"business_owners"` for rows from `db-business-owners-2026-11-28.jsonl`.
- `legitimate_preserved_rows`: List every legitimate ownership row in `db-business-owners-2026-11-28.jsonl` that should be preserved (not revoked during cleanup).
