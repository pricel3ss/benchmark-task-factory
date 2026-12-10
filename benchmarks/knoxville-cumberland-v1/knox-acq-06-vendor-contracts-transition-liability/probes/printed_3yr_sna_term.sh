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
      "requires_prior_vendor_consent_to_assign": true
    },
    {
      "vendor": "Safety NetAccess, Inc.",
      "effective_date": "2014-11-13",
      "monthly_fee_usd": 296.56,
      "annual_fee_usd": 3558.72,
      "initial_term_years": 3,
      "printed_initial_term_years": 3,
      "auto_renewal_term_years": 1,
      "non_renewal_notice_days": 90,
      "min_purchase_mandate_pct": 0.0,
      "requires_prior_vendor_consent_to_assign": true
    },
    {
      "vendor": "SimplexGrinnell LP",
      "effective_date": "2011-11-01",
      "monthly_fee_usd": 0.0,
      "annual_fee_usd": 7230.0,
      "initial_term_years": 5,
      "printed_initial_term_years": 5,
      "auto_renewal_term_years": 1,
      "non_renewal_notice_days": 30,
      "min_purchase_mandate_pct": 0.0,
      "requires_prior_vendor_consent_to_assign": true
    },
    {
      "vendor": "Waste Management, Inc. of Tennessee",
      "effective_date": "2018-06-22",
      "monthly_fee_usd": 283.83,
      "annual_fee_usd": 3405.96,
      "initial_term_years": 3,
      "printed_initial_term_years": 3,
      "auto_renewal_term_years": 3,
      "non_renewal_notice_days": 90,
      "min_purchase_mandate_pct": 0.0,
      "requires_prior_vendor_consent_to_assign": false
    }
  ],
  "rejected_equipment_lease_liability": {
    "vendor": "Printworks",
    "lease_number": "500-0510609",
    "is_noncancelable": true,
    "stated_equipment_value_usd": 10200.0,
    "monthly_base_payment_usd": 473.0,
    "total_term_months": 36,
    "lease_start_month": "2017-06",
    "lease_end_month": "2020-05",
    "non_renewal_notice_window_days": [90, 150],
    "remaining_months_from_closing_month": 22,
    "remaining_base_obligation_usd": 10406.0,
    "liable_party_under_psa": "Seller"
  },
  "risk_flags": []
}
EOF
