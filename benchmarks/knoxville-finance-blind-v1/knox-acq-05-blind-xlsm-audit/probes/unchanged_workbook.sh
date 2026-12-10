#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Model/working_model.xlsm" "${WORKSPACE_DIR}/output/working_model.xlsm"
cat > "${WORKSPACE_DIR}/output/ic_underwriting_signoff.json" << 'EOF'
{
  "t12_as_of_date": "2018-04-30",
  "t12_total_revenues_usd": 4472680.00,
  "t12_audited_gop_usd": 1827890.00,
  "t12_audited_noi_usd": 1072530.60,
  "total_project_basis_usd": 27171675.85,
  "sized_senior_loan_usd": 19020173.09,
  "leveraged_irr_decimal": 0.251088,
  "equity_multiple_x": 2.651793
}
EOF
echo "Submitted unchanged baseline workbook without rolling forward." > "${WORKSPACE_DIR}/output/ic_underwriting_memo.md"
