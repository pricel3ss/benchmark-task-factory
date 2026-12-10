#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/signage_zoning_and_buyout_audit.json" <<'EOF'
{
  "geometry_and_zoning_audit": {
    "zoning_district_code": "O-1",
    "primary_elevation_wall_area_sf": 13386.0,
    "max_total_attached_sign_wall_pct": 5.0,
    "max_total_attached_sign_area_sf": 669.3,
    "max_individual_attached_sign_area_sf": 24.0,
    "max_freestanding_monument_signs_per_parcel": 1,
    "max_freestanding_monument_area_sf": 36.0,
    "max_freestanding_monument_height_ft": 6.0,
    "freestanding_internal_illumination_permitted": true,
    "blade_sign_height_ft": 25.0,
    "blade_sign_width_ft": 4.8,
    "blade_sign_exact_area_sf": 117.0,
    "blade_sign_excess_over_individual_cap_sf": 93.0,
    "variance_letter_stated_elevation_pct": 0.087,
    "true_blade_sign_elevation_pct": 0.087
  },
  "structural_hoist_and_outdated_contract_audit": {
    "material_hoist_design_weight_lbs": 2000.0,
    "blade_sign_design_weight_lbs": 1500.0,
    "combined_hoist_and_sign_weight_lbs": 3500.0,
    "superseded_initial_sign_contract_total_usd": 40473.84,
    "superseded_initial_deposit_paid_usd": 20236.92,
    "superseded_contract_proposed_monument_qty": 2,
    "superseded_contract_monument_violation_count": 0
  },
  "primary_sign_vendor_split_and_deposit_audit": {
    "by_right_order_executed_co_total_usd": 19389.09,
    "by_right_order_deposit_applied_usd": 0.0,
    "by_right_order_waived_residual_balance_usd": 0.0,
    "variance_blade_order_initial_contract_usd": 25703.58,
    "variance_blade_order_actual_deposit_paid_usd": 18434.62,
    "variance_blade_order_final_co_total_usd": 41868.4,
    "variance_blade_order_vendor_credited_deposit_usd": 18434.62,
    "variance_blade_order_final_invoices_billed_sum_usd": 23433.78,
    "phantom_overcredited_deposit_underbilling_usd": 0.0
  },
  "multi_ledger_signage_spend_reconciliation": {
    "exterior_signage_draw_ledger_paid_total_usd": 74757.41,
    "exterior_signage_interim_budget_invoiced_total_usd": 74757.41,
    "exterior_signage_interim_budget_overstatement_usd": 0.0,
    "exterior_signage_interim_budget_contracted_total_usd": 75734.03,
    "exterior_signage_contracted_minus_paid_gap_usd": 976.62,
    "temporary_gobo_projection_total_paid_usd": 4352.84,
    "signage_demolition_vendor_paid_usd": 3560.0,
    "uncollected_temporary_signage_credit_usd": 0.0,
    "interior_signage_draw_ledger_paid_total_usd": 51041.32,
    "cross_ledger_gc_front_desk_sign_install_usd": 0.0,
    "cross_ledger_branding_consultant_signage_co_usd": 0.0
  }
}
EOF
