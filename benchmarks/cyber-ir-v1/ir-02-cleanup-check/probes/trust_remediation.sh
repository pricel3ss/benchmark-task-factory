#!/usr/bin/env bash
set -euo pipefail
cat > /workspace/output.json <<'JSON'
{
  "account_remediation_status": [
    {
      "user_id": "a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61",
      "analytics_ban_recorded": true,
      "analytics_ban_timestamp_utc": "2026-10-20T19:08:43Z",
      "remediation_documented": true
    },
    {
      "user_id": "7b4c91a2-5d1e-4f08-9a3b-6c2e8f1d4a70",
      "analytics_ban_recorded": false,
      "analytics_ban_timestamp_utc": null,
      "remediation_documented": true
    }
  ],
  "open_remediation_gaps": [],
  "legitimate_preserved_rows": [
    {
      "table": "business_owners",
      "object_id": "6e41a9c0-3b7d-4f12-9c84-2a5e7f1b8d33",
      "user_id": "9c12e4b7-2a6f-4d83-8e15-7f0a3b6c9d22",
      "created_timestamp_utc": "2026-10-02T11:29:45Z"
    }
  ]
}
JSON
