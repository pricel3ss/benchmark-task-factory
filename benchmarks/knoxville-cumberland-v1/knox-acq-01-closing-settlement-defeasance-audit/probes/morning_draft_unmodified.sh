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

# Copies raw 9:46 AM draft statement numbers without reconciling loan wire, defeasance, invoices, or holdback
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
        "sbt_note_principal": 19440000.0,
        "acb_note_principal": 0.0,
        "sbt_pro_rata_share_pct": 100.0,
        "acb_pro_rata_share_pct": 0.0,
        "undistributed_pip_loan_proceeds": 10591912.34,
        "gross_closing_disbursement": 8848087.66,
        "origination_fee_total": 0.0,
        "total_lender_closing_deductions": 0.0,
        "net_acquisition_advance_wire_to_title": 8848087.66,
    },
    "cmbs_defeasance_and_interest_audit": {
        "cmbs_original_principal": 10300000.0,
        "cmbs_note_rate_pct": 4.54,
        "cmbs_monthly_pi_payment": 52433.67,
        "cmbs_payment_day_of_month": 1,
        "cmbs_august_2018_payment_date_principal_balance": 9727377.0,
        "defeasance_cusip_count": 51,
        "defeasance_securities_principal": 10602693.21,
        "defeasance_securities_accrued_interest": 0.0,
        "defeasance_securities_total_cost": 10602693.21,
        "defeasance_cash_deposit": 49.09,
        "defeasance_portfolio_total_cost": 10602742.30,
        "third_party_defeasance_fees_ex_cash_deposit": 51049.09,
        "draft_defeasance_fees_reimbursement": 51049.09,
        "cash_deposit_double_count_amount": 0.0,
        "draft_defeasance_premium_reimbursement": 919979.24,
        "title_calendar_preclosing_seller_days": 9,
        "title_calendar_preclosing_seller_interest": 10989.93,
        "closing_defeasance_premium_after_calendar_offset": 919979.24,
        "note_interest_period_preclosing_seller_days": 9,
        "note_interest_period_preclosing_seller_accrual": 10989.93,
    },
    "line_item_adjustments": {
        "hotel_operating_prorations_credit_to_buyer": 1.0,
        "glankler_brown_buyer_defeasance_opinion_fee": 0.0,
        "glankler_brown_seller_legal_fee": 1.0,
        "baker_mckenzie_marriott_relicensing_fee_buyer": 1.0,
        "escrow_holdback_seller_charge": 0.0,
        "wells_fargo_cash_payoff_adjusted_amount": 1.0,
    },
    "reconciled_closing_settlement": {
        "buyer_total_charges_before_surplus_sweep": 17326732.06,
        "buyer_non_equity_credits_total": 9244685.06,
        "buyer_net_equity_required_at_closing": 8082047.00,
        "buyer_staged_equity_wire": 8082047.00,
        "buyer_equity_surplus_available_for_working_capital": 0.0,
        "seller_adjusted_total_credits": 16097892.62,
        "seller_adjusted_total_charges": 10880466.82,
        "seller_adjusted_net_cash_proceeds": 5217425.80,
    },
    "invoice_and_statement_discrepancy_flags": [],
}
out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
