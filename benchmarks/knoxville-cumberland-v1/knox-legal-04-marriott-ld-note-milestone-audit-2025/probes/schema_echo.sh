#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/marriott_note_payoff_audit.json" <<'EOF'
{
  "contract_parameters": {
    "termination_execution_date": "",
    "system_departure_date": "",
    "milestone_1_deadline": "",
    "outside_due_date": "",
    "milestone_2_max_months_from_submission": 0,
    "excluded_named_pipeline_hotels_count": 0,
    "stepdown_balances_after_1_2_3_openings_usd": [0.0, 0.0, 0.0],
    "default_interest_rate_pct": 0.0,
    "day_count_basis": "",
    "per_diem_default_interest_0_1_2_openings_usd": [0.0, 0.0, 0.0]
  },
  "pipeline_qualification": [
    {
      "project_id": "PHG-M01",
      "milestone_2_deadline": "",
      "timely_qualifying_application_at_milestone_1": false,
      "qualifies_for_waiver": false,
      "disqualification_code": ""
    }
  ],
  "principal_and_payoff_as_of_2025_08_15": {
    "timely_qualifying_applications_count": 0,
    "qualifying_openings_count": 0,
    "total_principal_waived_usd": 0.0,
    "remaining_unpaid_principal_usd": 0.0,
    "milestone_1_shortfall_tranche_principal_usd": 0.0,
    "milestone_1_shortfall_due_date": "",
    "milestone_1_shortfall_elapsed_days": 0,
    "milestone_2_failed_tranche_principal_usd": 0.0,
    "milestone_2_failed_due_date": "",
    "milestone_2_failed_elapsed_days": 0,
    "maturity_residual_principal_usd": 0.0,
    "maturity_date_elapsed_days": 0,
    "holder_acceleration_accrued_default_interest_usd": 0.0,
    "holder_acceleration_total_payoff_usd": 0.0,
    "maker_maturity_defense_accrued_default_interest_usd": 0.0,
    "maker_maturity_defense_total_payoff_usd": 0.0,
    "disputed_default_interest_spread_usd": 0.0
  },
  "wire_and_recourse_audit": {
    "authoritative_wire_aba": "",
    "authoritative_wire_swift": "",
    "authoritative_wire_account_number": "",
    "authoritative_wire_unit_code": "",
    "superseded_draft_wire_swift": "",
    "superseded_draft_wire_unit_code": "",
    "corporate_guarantor_entity": "",
    "guaranty_survives_termination": false,
    "note_secured_by_knoxville_real_property_lien": false,
    "legal_audit_flags": []
  }
}
EOF
cat > "${WS}/deliverables/guarantor_liability_memo.md" <<'EOF'
## 1. Executive Summary
Schema echo test.
## 2. Pipeline Qualification Analysis
Schema echo test.
## 3. Default Interest Accrual & Contractual Accrual-Start Dispute
Schema echo test.
## 4. Guarantor Exposure, Collateral Status & Authoritative Wire Instructions
Schema echo test.
EOF
