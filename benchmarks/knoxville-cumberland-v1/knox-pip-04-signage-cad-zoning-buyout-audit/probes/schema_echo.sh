#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/signage_zoning_and_buyout_audit.json" <<'EOF'
{
  "geometry_and_zoning_audit": {
    "zoning_district_code": "",
    "primary_elevation_wall_area_sf": 0.0,
    "max_total_attached_sign_wall_pct": 0.0,
    "max_total_attached_sign_area_sf": 0.0,
    "max_individual_attached_sign_area_sf": 0.0,
    "max_freestanding_monument_signs_per_parcel": 0,
    "max_freestanding_monument_area_sf": 0.0,
    "max_freestanding_monument_height_ft": 0.0,
    "freestanding_internal_illumination_permitted": false,
    "blade_sign_height_ft": 0.0,
    "blade_sign_width_ft": 0.0,
    "blade_sign_exact_area_sf": 0.0,
    "blade_sign_excess_over_individual_cap_sf": 0.0,
    "variance_letter_stated_elevation_pct": 0.0,
    "true_blade_sign_elevation_pct": 0.0
  },
  "structural_hoist_and_outdated_contract_audit": {
    "material_hoist_design_weight_lbs": 0.0,
    "blade_sign_design_weight_lbs": 0.0,
    "combined_hoist_and_sign_weight_lbs": 0.0,
    "superseded_initial_sign_contract_total_usd": 0.0,
    "superseded_initial_deposit_paid_usd": 0.0,
    "superseded_contract_proposed_monument_qty": 0,
    "superseded_contract_monument_violation_count": 0
  },
  "primary_sign_vendor_split_and_deposit_audit": {
    "by_right_order_executed_co_total_usd": 0.0,
    "by_right_order_deposit_applied_usd": 0.0,
    "by_right_order_waived_residual_balance_usd": 0.0,
    "variance_blade_order_initial_contract_usd": 0.0,
    "variance_blade_order_actual_deposit_paid_usd": 0.0,
    "variance_blade_order_final_co_total_usd": 0.0,
    "variance_blade_order_vendor_credited_deposit_usd": 0.0,
    "variance_blade_order_final_invoices_billed_sum_usd": 0.0,
    "phantom_overcredited_deposit_underbilling_usd": 0.0
  },
  "multi_ledger_signage_spend_reconciliation": {
    "exterior_signage_draw_ledger_paid_total_usd": 0.0,
    "exterior_signage_interim_budget_invoiced_total_usd": 0.0,
    "exterior_signage_interim_budget_overstatement_usd": 0.0,
    "exterior_signage_interim_budget_contracted_total_usd": 0.0,
    "exterior_signage_contracted_minus_paid_gap_usd": 0.0,
    "temporary_gobo_projection_total_paid_usd": 0.0,
    "signage_demolition_vendor_paid_usd": 0.0,
    "uncollected_temporary_signage_credit_usd": 0.0,
    "interior_signage_draw_ledger_paid_total_usd": 0.0,
    "cross_ledger_gc_front_desk_sign_install_usd": 0.0,
    "cross_ledger_branding_consultant_signage_co_usd": 0.0
  }
}
EOF
