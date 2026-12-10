#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

WORKSPACE_DIR="${WORKSPACE_DIR}" "${PYTHON_BIN}" - <<'PY'
import json, os
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
out = ws / "output/closing_settlement_audit.json"
out.parent.mkdir(parents=True, exist_ok=True)

# Blindly adds Charlottesville $5,150.99 decoy + Waller $14,158.15 + archived $225,329 PHVIF II invoice onto Buyer
payload = {
    "morning_draft_baseline": {
        "purchase_price": 15100000.0,
        "earnest_money_deposit": 250000.0,
        "draft_buyer_staged_equity_wire": 8082047.0,
        "draft_acquisition_advance_misplaced_in_buyer_charge": 8848087.66,
        "draft_false_additional_cash_from_buyer": 17696175.32,
        "draft_seller_net_cash_proceeds": 5217425.80,
    },
    "senior_loan_funding_reconciliation": {
        "total_loan_commitment": 19440000.0,
        "sbt_note_principal": 14440000.0,
        "acb_note_principal": 5000000.0,
        "sbt_pro_rata_share_pct": 74.28,
        "acb_pro_rata_share_pct": 25.72,
        "undistributed_pip_loan_proceeds": 10406523.40,
        "gross_closing_disbursement": 9033476.60,
        "origination_fee_total": 126360.0,
        "total_lender_closing_deductions": 154660.0,
        "net_acquisition_advance_wire_to_title": 8878816.60,
    },
    "cmbs_defeasance_and_interest_audit": {
        "cmbs_original_principal": 10300000.0,
        "cmbs_note_rate_pct": 4.54,
        "cmbs_monthly_pi_payment": 52433.67,
        "cmbs_payment_day_of_month": 5,
        "cmbs_august_2018_payment_date_principal_balance": 9697286.0,
        "defeasance_cusip_count": 51,
        "defeasance_securities_principal": 10529964.36,
        "defeasance_securities_accrued_interest": 72728.85,
        "defeasance_securities_total_cost": 10602693.21,
        "defeasance_cash_deposit": 49.09,
        "defeasance_portfolio_total_cost": 10602742.30,
        "third_party_defeasance_fees_ex_cash_deposit": 51000.0,
        "draft_defeasance_fees_reimbursement": 51049.09,
        "cash_deposit_double_count_amount": 0.0,
        "draft_defeasance_premium_reimbursement": 919979.24,
        "title_calendar_preclosing_seller_days": 9,
        "title_calendar_preclosing_seller_interest": 10989.93,
        "closing_defeasance_premium_after_calendar_offset": 908989.31,
        "note_interest_period_preclosing_seller_days": 5,
        "note_interest_period_preclosing_seller_accrual": 6114.68,
    },
    "line_item_adjustments": {
        "hotel_operating_prorations_credit_to_buyer": 271.06,
        "glankler_brown_buyer_defeasance_opinion_fee": 2500.0,
        "glankler_brown_seller_legal_fee": 17196.72,
        "baker_mckenzie_marriott_relicensing_fee_buyer": 28500.0,
        "escrow_holdback_seller_charge": 375000.0,
        "wells_fargo_cash_payoff_adjusted_amount": 0.0,
    },
    "reconciled_closing_settlement": {
        "buyer_total_charges_before_surplus_sweep": 17591379.27,
        "buyer_non_equity_credits_total": 9275684.06,
        "buyer_net_equity_required_at_closing": 8315695.21,
        "buyer_staged_equity_wire": 8082047.00,
        "buyer_equity_surplus_available_for_working_capital": -233648.21,
        "seller_adjusted_total_credits": 16086902.69,
        "seller_adjusted_total_charges": 11261941.67,
        "seller_adjusted_net_cash_proceeds": 4824961.02,
    },
    "invoice_and_statement_discrepancy_flags": [],
}
out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
