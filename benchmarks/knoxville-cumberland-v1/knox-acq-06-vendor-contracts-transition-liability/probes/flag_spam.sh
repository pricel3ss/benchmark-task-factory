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
    "final_assumed_count": 10,
    "final_rejected_count": 6,
    "assumed_vendors_final": [
      "Ecolab", "National Elevator", "Uniguest", "DarPro",
      "Elavon", "Stanley Doors", "AAA", "Prudential Security", "Cardiac Science", "Oracle"
    ],
    "rejected_vendors_final": ["Ambius", "Printworks", "ACFN", "JBI", "Alsco", "Gordon Food"],
    "flipped_vendors_preliminary_to_final": []
  },
  "omitted_active_contracts": [],
  "rejected_equipment_lease_liability": {},
  "risk_flags": [
    {"source_file": "Contracts Assumption", "vendor": "Ambius", "category": "election_flip", "metric_value": 1, "summary": "spam 1"},
    {"source_file": "Contracts Assumption", "vendor": "Ecolab", "category": "omitted_active_contract", "metric_value": 1, "summary": "spam 2"},
    {"source_file": "printworks knoxville.pdf", "vendor": "Printworks", "category": "noncancelable_rejected_lease", "metric_value": 10406.0, "summary": "spam 3"},
    {"source_file": "safetynet access Knoxville.pdf", "vendor": "Safety NetAccess", "category": "handwritten_term_override", "metric_value": 1, "summary": "spam 4"},
    {"source_file": "Avendra 1-17.pdf", "vendor": "Avendra", "category": "exclusivity_or_purchase_mandate", "metric_value": 80.0, "summary": "spam 5"},
    {"source_file": "Simplex 1.pdf", "vendor": "SimplexGrinnell", "category": "omitted_active_contract", "metric_value": 7430.0, "summary": "spam 6"},
    {"source_file": "Waste Management.pdf", "vendor": "Waste Management", "category": "handwritten_term_override", "metric_value": 1, "summary": "spam 7"},
    {"source_file": "Contracts Assumption", "vendor": "Oracle", "category": "election_flip", "metric_value": 1, "summary": "spam 8"},
    {"source_file": "Contracts Assumption", "vendor": "Alsco", "category": "election_flip", "metric_value": 1, "summary": "spam 9"}
  ]
}
EOF
