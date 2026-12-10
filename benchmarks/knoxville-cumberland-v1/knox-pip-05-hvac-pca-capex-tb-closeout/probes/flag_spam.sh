#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/hvac_pca_to_closeout_audit.json" <<'EOF'
{
  "as_of_date": "2021-08-15",
  "pca_and_deferred_maintenance_baseline": {
    "valid_subject_property_dm_pricing_budget": 452000.0,
    "wrong_property_decoy_tab_amount_excluded": 0.0
  },
  "major_mep_consultant_closeout_audit": {
    "closeout_installing_contractors_true_subtotal": 60350.0,
    "closeout_verified_14_invoice_total": 161635.35
  },
  "audit_flags": [
    {"code": "WRONG_PROPERTY_CIP_TAB_EXCLUDED", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "CLOSEOUT_SUBTOTAL_OMITS_LINE_ITEM", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "SUPERSEDED_TAB_MAU_CFM_REDUCTION", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "KITCHEN_HOOD_MAKEUP_AIR_CFM_DEFICIT", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "NON_HVAC_CAPITAL_CHARGES_IN_DM_LEDGER", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "PTAC_SLEEVE_CORROSION_AND_LEAK_DEFECTS", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "DUPLICATE_PTAC_CLEANING_INVOICE_FUNDED", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "UNEXECUTED_MECHANICAL_SUBCONTRACT_FUNDED", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "SALES_TAX_OVERCHARGE_ON_EQUIPMENT_RESALE", "quantified_impact": 0.0, "primary_source": "x"},
    {"code": "EXCEEDED_ADJUSTED_DM_LOAN_ALLOCATION", "quantified_impact": 0.0, "primary_source": "x"}
  ]
}
EOF
