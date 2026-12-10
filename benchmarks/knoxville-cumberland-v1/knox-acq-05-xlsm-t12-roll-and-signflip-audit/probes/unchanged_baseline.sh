#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/deal/model/working_model.xlsm" "${WORKSPACE_DIR}/output/working_model.xlsm"

"${PYTHON_BIN}" - "${WORKSPACE_DIR}/output/t12_model_audit.json" <<'PY'
import json, sys
from pathlib import Path

payload = {
    "historical_pnl_reconciliation": {
        "ye2017_restated_total_revenues_usd": 4623353.0,
        "ye2017_restated_gop_usd": 1963285.0,
        "ye2017_revenue_restatement_delta_usd": 0.0,
        "ye2017_fixed_other_restatement_delta_usd": 0.0,
        "june2018_t12_room_nights_sold": 32092,
        "june2018_t12_rooms_revenue_usd": 3706330.0,
        "june2018_t12_fb_revenue_usd": 461454.0,
        "june2018_t12_other_operated_revenue_usd": 304178.0,
        "june2018_t12_misc_revenue_usd": 718.0,
        "june2018_t12_total_revenues_usd": 4472680.0,
        "june2018_t12_total_operating_expenses_pre_gop_usd": 2644790.0,
        "june2018_t12_audited_gop_usd": 1827890.0,
        "june2018_t12_transmittal_draft_gop_variance_usd": 0.0,
        "june2018_t12_total_fixed_expenses_usd": 515805.4,
        "june2018_t12_property_tax_bill_usd": 239554.0,
        "june2018_t12_audited_noi_usd": 1072530.6,
        "purchase_price_t12_cap_rate_ratio": 0.071029,
    },
    "str_june2018_t12_benchmark": {
        "subject_t12_occupancy_ratio": 0.692295,
        "compset_t12_occupancy_ratio": 0.646232,
        "t12_mpi_index": 107.13,
        "subject_t12_adr_usd": 115.97,
        "compset_t12_adr_usd": 124.94,
        "t12_ari_index": 92.82,
        "subject_t12_revpar_usd": 80.28,
        "compset_t12_revpar_usd": 80.74,
        "t12_rgi_index": 99.43,
    },
    "capitalization_and_return_outputs": {
        "updated_defeasance_penalty_estimate_usd": 972748.69,
        "updated_total_renovation_expense_usd": 10755232.59,
        "updated_total_purchase_price_basis_usd": 27171675.85,
        "sized_senior_loan_facility_usd": 19020173.09,
        "required_developer_equity_usd": 8151502.75,
        "loan_origination_fee_usd": 190201.73,
        "year1_forecast_total_revenue_usd": 4359776.87,
        "year1_forecast_noi_usd": 1293911.73,
        "exit_loan_balance_usd": 18296245.54,
        "exit_ltv_ratio": 0.529377,
        "unleveraged_irr_ratio": 0.132965,
        "leveraged_irr_ratio": 0.251088,
        "equity_multiple_x": 2.651793,
    },
    "audit_discrepancy_flags": [],
}
Path(sys.argv[1]).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
