#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/dual_gc_co_attribution_audit.json" <<'EOF'
{
  "as_of_date": "2021-03-15",
  "exterior_prime_contract_and_ve": {
    "original_proposal_amount": 2279755.0,
    "accepted_ve_credit_total": -403907.0,
    "rejected_ve_alternates_total": -218253.0,
    "executed_base_contract_amount": 1875848.0
  },
  "interior_consolidation_and_fees": {
    "consolidated_interior_contract_amount": 5172465.72,
    "approved_co_rollup_amount": 290855.69,
    "post_closeout_direct_invoice_total": 59320.0
  },
  "prime_pco_and_total_gc_reconciliation": {
    "non_interior_prime_pco_net_total": 220840.0,
    "total_combined_gc_spend": 7626338.0
  },
  "audit_flags": [
    {"code": "OWNER_TRACKER_CO_TRANSPOSITION", "dollar_impact": 0.0, "primary_source": "tracker"},
    {"code": "PRIME_GC_CONSOLIDATION_FEE_SPREAD", "dollar_impact": 0.0, "primary_source": "sov"},
    {"code": "PAYMENT_SCHEDULE_VE_CLAWBACK", "dollar_impact": 0.0, "primary_source": "inv"},
    {"code": "WINDOW_VE_SCOPE_BACKFIRE", "dollar_impact": 0.0, "primary_source": "co"},
    {"code": "STRUCTURAL_SLAB_STRIKE_AND_SCANNING", "dollar_impact": 0.0, "primary_source": "pco"},
    {"code": "PRIME_GC_CO_SURCHARGE_PASS_THROUGH", "dollar_impact": 0.0, "primary_source": "inv"},
    {"code": "DUPLICATE_RETAINAGE_BILLING", "dollar_impact": 0.0, "primary_source": "draw"},
    {"code": "EXPIRED_INSURANCE_SURCHARGE", "dollar_impact": 0.0, "primary_source": "ins"},
    {"code": "UNAUTHORIZED_ALLOWANCE_OVERRUN", "dollar_impact": 0.0, "primary_source": "allow"},
    {"code": "TAX_EXEMPT_SALES_TAX_OVERCHARGE", "dollar_impact": 0.0, "primary_source": "tax"}
  ]
}
EOF
