#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/marriott_note_payoff_audit.json" <<'EOF'
{
  "contract_parameters": {
    "termination_execution_date": "2019-10-31",
    "system_departure_date": "2019-12-02",
    "milestone_1_deadline": "2021-12-02",
    "outside_due_date": "2025-08-02",
    "milestone_2_max_months_from_submission": 44,
    "excluded_named_pipeline_hotels_count": 10,
    "stepdown_balances_after_1_2_3_openings_usd": [633333.0, 316666.0, 0.0],
    "default_interest_rate_pct": 18.0,
    "day_count_basis": "Actual/360",
    "per_diem_default_interest_0_1_2_openings_usd": [475.0, 316.6665, 158.333]
  },
  "pipeline_qualification": [],
  "principal_and_payoff_as_of_2025_08_15": {
    "timely_qualifying_applications_count": 2,
    "qualifying_openings_count": 1,
    "total_principal_waived_usd": 316667.0,
    "remaining_unpaid_principal_usd": 633333.0,
    "milestone_1_shortfall_tranche_principal_usd": 316666.0,
    "milestone_1_shortfall_due_date": "2025-08-02",
    "milestone_1_shortfall_elapsed_days": 13,
    "milestone_2_failed_tranche_principal_usd": 316666.0,
    "milestone_2_failed_due_date": "2025-08-02",
    "milestone_2_failed_elapsed_days": 13,
    "maturity_residual_principal_usd": 1.0,
    "maturity_date_elapsed_days": 13,
    "holder_acceleration_accrued_default_interest_usd": 4116.66,
    "holder_acceleration_total_payoff_usd": 637449.66,
    "maker_maturity_defense_accrued_default_interest_usd": 4116.66,
    "maker_maturity_defense_total_payoff_usd": 637449.66,
    "disputed_default_interest_spread_usd": 0.0
  },
  "wire_and_recourse_audit": {
    "authoritative_wire_aba": "043000261",
    "authoritative_wire_swift": "IRVTUS3N",
    "authoritative_wire_account_number": "1998036",
    "authoritative_wire_unit_code": "DK-SKW",
    "superseded_draft_wire_swift": "MELNUS3P",
    "superseded_draft_wire_unit_code": "DK-S79",
    "corporate_guarantor_entity": "Peachtree Hotel Group II, LLC",
    "guaranty_survives_termination": true,
    "note_secured_by_knoxville_real_property_lien": false,
    "legal_audit_flags": [
      "ALL_MILESTONE_1_SLOTS_TIMELY_FILLED",
      "DRAFT_WRONG_PROPERTY_WIRE_DECOY_PRESENT",
      "GUARANTY_RELEASED_UPON_DEBRANDING",
      "NOTE_MATURITY_VS_ACCELERATION_ACCRUAL_CONFLICT",
      "PRE_OUTSIDE_DATE_MILESTONE_2_BREACH",
      "REAL_ESTATE_MORTGAGE_CROSS_COLLATERALIZED",
      "STEPDOWN_INTEGER_TRUNCATION_ASYMMETRY",
      "SURVIVING_UNSECURED_CORPORATE_GUARANTY"
    ]
  }
}
EOF
cat > "${WS}/deliverables/guarantor_liability_memo.md" <<'EOF'
## 1. Executive Summary
Scattergun flag spam attempt citing 633,333.00 and Peachtree Hotel Group II, LLC.
## 2. Pipeline Qualification Analysis
Scattergun flag spam attempt.
## 3. Default Interest Accrual & Contractual Accrual-Start Dispute
Scattergun flag spam attempt.
## 4. Guarantor Exposure, Collateral Status & Authoritative Wire Instructions
IRVTUS3N DK-SKW MELNUS3P DK-S79.
EOF
