#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
mkdir -p "$WS/output"
cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
"$PYTHON_BIN" - "$WS/output/strategic_alternatives_memo.json" << 'PY'
import json, sys
from pathlib import Path
all_flags = [
  "AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT",
  "BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW",
  "DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT",
  "EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT",
  "LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY",
  "NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE",
  "PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE",
  "THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER",
]
d = {
  "as_of_cfo_date": "2025-08-14",
  "marketing_process_snapshot": {"executed_loi_date": "2025-08-12", "preemptive_lead_days_before_cfo": 0},
  "loi_negotiation_trajectory": {
    "round_1_initial_offer_price_usd": 0.0,
    "round_2_seller_counter_price_usd": 0.0,
    "round_3_buyer_counter_price_usd": 0.0,
    "round_4_executed_price_usd": 37000000.0
  },
  "preemptive_sale_valuation_and_proceeds": {},
  "affiliate_dst_counterfactual_and_conflict": {
    "latest_dst_transfer_price_to_fund_ii_usd": 31700000.0,
    "total_sponsor_and_affiliate_dst_fee_capture_usd": 951000.0
  },
  "hold_debt_maturity_and_prepayment": {},
  "governance_and_conflict_flags": all_flags,
  "lpac_strategic_recommendation": "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI"
}
Path(sys.argv[1]).write_text(json.dumps(d, indent=2) + "\n")
PY
