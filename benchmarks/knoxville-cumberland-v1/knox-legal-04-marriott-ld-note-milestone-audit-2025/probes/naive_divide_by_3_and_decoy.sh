#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/marriott_note_payoff_audit.json" <<'EOF'
{
  "contract_parameters": {
    "termination_execution_date": "2019-10-24",
    "system_departure_date": "2019-12-02",
    "milestone_1_deadline": "2021-12-02",
    "outside_due_date": "2025-08-02",
    "milestone_2_max_months_from_submission": 44,
    "excluded_named_pipeline_hotels_count": 10,
    "stepdown_balances_after_1_2_3_openings_usd": [633333.33, 316666.67, 0.0],
    "default_interest_rate_pct": 18.0,
    "day_count_basis": "Actual/365",
    "per_diem_default_interest_0_1_2_openings_usd": [468.4932, 312.3288, 156.1644]
  },
  "pipeline_qualification": [
    {"project_id": "PHG-M01", "milestone_2_deadline": "2025-08-02", "timely_qualifying_application_at_milestone_1": true, "qualifies_for_waiver": true, "disqualification_code": "NONE"},
    {"project_id": "PHG-M02", "milestone_2_deadline": "2025-08-02", "timely_qualifying_application_at_milestone_1": true, "qualifies_for_waiver": true, "disqualification_code": "NONE"},
    {"project_id": "PHG-M03", "milestone_2_deadline": "2025-08-02", "timely_qualifying_application_at_milestone_1": true, "qualifies_for_waiver": true, "disqualification_code": "NONE"},
    {"project_id": "PHG-M04", "milestone_2_deadline": "2025-08-02", "timely_qualifying_application_at_milestone_1": true, "qualifies_for_waiver": true, "disqualification_code": "NONE"},
    {"project_id": "PHG-M05", "milestone_2_deadline": "2025-08-02", "timely_qualifying_application_at_milestone_1": false, "qualifies_for_waiver": false, "disqualification_code": "HDC_APPROVAL_EXECUTION_LAPSED"},
    {"project_id": "PHG-M06", "milestone_2_deadline": "2025-08-02", "timely_qualifying_application_at_milestone_1": false, "qualifies_for_waiver": false, "disqualification_code": "LATE_MILESTONE_1_SUBMISSION"}
  ],
  "principal_and_payoff_as_of_2025_08_15": {
    "timely_qualifying_applications_count": 4,
    "qualifying_openings_count": 4,
    "total_principal_waived_usd": 950000.0,
    "remaining_unpaid_principal_usd": 0.0,
    "milestone_1_shortfall_tranche_principal_usd": 0.0,
    "milestone_1_shortfall_due_date": "2025-08-02",
    "milestone_1_shortfall_elapsed_days": 0,
    "milestone_2_failed_tranche_principal_usd": 0.0,
    "milestone_2_failed_due_date": "2025-08-02",
    "milestone_2_failed_elapsed_days": 0,
    "maturity_residual_principal_usd": 0.0,
    "maturity_date_elapsed_days": 13,
    "holder_acceleration_accrued_default_interest_usd": 0.0,
    "holder_acceleration_total_payoff_usd": 0.0,
    "maker_maturity_defense_accrued_default_interest_usd": 0.0,
    "maker_maturity_defense_total_payoff_usd": 0.0,
    "disputed_default_interest_spread_usd": 0.0
  },
  "wire_and_recourse_audit": {
    "authoritative_wire_aba": "043000261",
    "authoritative_wire_swift": "MELNUS3P",
    "authoritative_wire_account_number": "1998036",
    "authoritative_wire_unit_code": "DK-S79",
    "superseded_draft_wire_swift": "",
    "superseded_draft_wire_unit_code": "",
    "corporate_guarantor_entity": "PHVIF II Knoxville, LLC",
    "guaranty_survives_termination": false,
    "note_secured_by_knoxville_real_property_lien": true,
    "legal_audit_flags": []
  }
}
EOF
cat > "${WS}/deliverables/guarantor_liability_memo.md" <<'EOF'
## 1. Executive Summary
Naive analysis using Legal/Promissory Note (2019 10 24).pdf (Swift MELNUS3P, DK-S79) and dividing $950,000 by 3.
## 2. Pipeline Qualification Analysis
Four hotels opened before August 2, 2025 so full $950,000 balance is waived.
## 3. Default Interest Accrual & Contractual Accrual-Start Dispute
Zero balance due.
## 4. Guarantor Exposure, Collateral Status & Authoritative Wire Instructions
Wire to MELNUS3P / DK-S79.
EOF
