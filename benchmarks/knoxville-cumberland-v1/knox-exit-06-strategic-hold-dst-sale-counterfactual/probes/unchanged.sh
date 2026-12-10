#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
cat << 'JSON' > "$WS/output/strategic_alternatives_memo.json"
{
  "as_of_cfo_date": "2025-08-14",
  "marketing_process_snapshot": {},
  "loi_negotiation_trajectory": {},
  "preemptive_sale_valuation_and_proceeds": {},
  "affiliate_dst_counterfactual_and_conflict": {},
  "hold_debt_maturity_and_prepayment": {},
  "governance_and_conflict_flags": [],
  "lpac_strategic_recommendation": ""
}
JSON
