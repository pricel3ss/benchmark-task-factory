#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/contract_assumption_audit.json"
{
  "schedule_summary": {
    "inspection_deadline_date": "2018-06-28",
    "psa_closing_days_after_inspection_end": 30,
    "scheduled_closing_month": "2018-07",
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
  "omitted_active_contracts": [
    {
      "vendor": "Avendra, LLC",
      "effective_date": "2017-01-01",
      "monthly_fee_usd": 0.0,
      "annual_fee_usd": 0.0,
      "initial_term_years": 1,
      "printed_initial_term_years": 1,
      "auto_renewal_term_years": 1,
      "non_renewal_notice_days": 60,
      "min_purchase_mandate_pct": 80.0,
      "requires_prior_vendor_consent_to_assign": false
    }
  ],
  "rejected_equipment_lease_liability": {
    "vendor": "Printworks",
    "lease_number": "500-0403122",
    "is_noncancelable": false,
    "stated_equipment_value_usd": 10200.0,
    "monthly_base_payment_usd": 473.0,
    "total_term_months": 36,
    "lease_start_month": "2017-06",
    "lease_end_month": "2020-05",
    "non_renewal_notice_window_days": [90, 150],
    "remaining_months_from_closing_month": 23,
    "remaining_base_obligation_usd": 10879.0,
    "liable_party_under_psa": "Purchaser"
  },
  "risk_flags": []
}
EOF
