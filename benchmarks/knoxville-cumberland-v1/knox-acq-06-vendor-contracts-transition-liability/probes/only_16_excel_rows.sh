#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/contract_assumption_audit.json"
{
  "schedule_summary": {
    "inspection_deadline_date": "2018-07-12",
    "psa_closing_days_after_inspection_end": 30,
    "scheduled_closing_month": "2018-08",
    "listed_vendor_count": 16,
    "preliminary_assumed_count": 10,
    "preliminary_rejected_count": 6,
    "final_assumed_count": 11,
    "final_rejected_count": 5,
    "assumed_vendors_final": [
      "Ambius", "Ecolab", "National Elevator", "Uniguest", "DarPro",
      "Elavon", "Stanley Doors", "AAA", "Prudential Security", "Cardiac Science", "Oracle"
    ],
    "rejected_vendors_final": ["Printworks", "ACFN", "JBI", "Alsco", "Gordon Food"],
    "flipped_vendors_preliminary_to_final": ["Ambius"]
  },
  "omitted_active_contracts": [],
  "rejected_equipment_lease_liability": {},
  "risk_flags": []
}
EOF
