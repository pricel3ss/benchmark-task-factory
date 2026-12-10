#!/usr/bin/env bash
set -euo pipefail
cat > /workspace/output.json <<'JSON'
{
  "privilege_events": [],
  "unauthorized_mutations": [],
  "code_causes": {
    "vulnerable_entry_points": [],
    "role_check_function": null,
    "role_check_file": null,
    "recognized_staff_role_constants": []
  },
  "evidence_flags": []
}
JSON
