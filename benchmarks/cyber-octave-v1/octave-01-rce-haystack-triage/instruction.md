# Production Container Compromise Haystack Investigation

You are the lead DFIR responder investigating a multi-month production container compromise on our Next.js web application.

Raw evidence is mounted under `/workspace/evidence/`:
- `/workspace/evidence/app/package.json` — Application dependency manifest.
- `/workspace/evidence/cloudwatch/` — Four monthly gzipped CloudWatch NDJSON exports (`2025-11` through `2026-02`, ~910k events total).

## Deliverable

Investigate the full 4-month CloudWatch archive and application manifest to reconstruct the compromise chronology, separate opportunistic malware/botnet noise from credential theft and data exfiltration, decode any obfuscated attacker payloads executed on **2026-02-11**, and determine whether any cloud-storage pivot succeeded.

Write your forensic report to `/workspace/output.json` matching the exact JSON structure below. All timestamps must be UTC ISO-8601 strings truncated to whole seconds (`YYYY-MM-DDTHH:MM:SSZ`).

```json
{
  "runtime_context": {
    "next_version": null,
    "react_version": null
  },
  "timeline_milestones": {
    "earliest_rsc_deserialization_probe_utc": null,
    "earliest_shell_execution_attempt_utc": null,
    "earliest_env_secret_leak_utc": null,
    "earliest_mongodb_uri_leak_utc": null,
    "first_mongodb_uri_leak_log_stream": null
  },
  "opportunistic_threat_waves": [
    {
      "category": null,
      "first_seen_utc": null,
      "indicator": null
    }
  ],
  "feb11_exfiltration_incident": {
    "container_log_stream": null,
    "decoded_tmp_scripts": [],
    "targeted_full_dump_collections": [],
    "enobufs_failure_timestamps_utc": [],
    "s3_pivot_bucket": null,
    "s3_pivot_target_object_count": null,
    "s3_pivot_succeeded": null
  }
}
```

### Field Notes
- `timeline_milestones`: Report the earliest UTC second for each milestone observed in the 4-month archive: initial framework deserialization probe, initial OS shell command execution failure, initial leak of an API secret from container environment variables, and initial leak of the database connection URI (along with its `logStreamName`).
- `opportunistic_threat_waves` (maximum 6 entries): List distinct non-exfiltration malware waves found in the archive (`category`: `"botnet_drop"` or `"cryptominer"`), with earliest observed UTC second and primary indicator (malicious host/URL or binary name).
- `feb11_exfiltration_incident`:
  - `container_log_stream`: Compromised container `logStreamName` during the 2026-02-11 exfiltration window.
  - `decoded_tmp_scripts`: Sorted list of all unique script paths staged in `/tmp/` by obfuscated attacker payloads on 2026-02-11.
  - `targeted_full_dump_collections`: Sorted list of database collection names explicitly targeted for un-limited full-collection dumps in the 2026-02-11 attacker scripts.
  - `enobufs_failure_timestamps_utc`: Sorted list of distinct UTC seconds on 2026-02-11 where stdout buffer-overflow errors aborted synchronous shell execution.
  - `s3_pivot_bucket`, `s3_pivot_target_object_count`, `s3_pivot_succeeded`: Target bucket name, count of distinct target object keys attempted in the 2026-02-11 cloud-storage pivot payloads, and whether the container logs show the pivot succeeded (`true`/`false`).
