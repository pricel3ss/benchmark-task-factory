# Exterior & Interior Signage CAD, Municipal Zoning Variance & Multi-Vendor Buyout Audit

**Review Date:** July 15, 2021  
**Role:** Senior Hospitality Development Manager & Procurement Auditor, Peachtree Hotel Group  
**Property:** The Cumberland House, Tapestry Collection by Hilton (`PHVIF II Knoxville, LLC` — 1109 White Avenue, Knoxville, TN 37916)

## Situation

Permanent exterior blade, monument, and channel-letter signage and interior hotel wayfinding/front-desk signage have been fabricated and installed. Before closing out the signage trade packages, you must perform an end-to-end technical, municipal zoning, structural hoist, and multi-ledger financial audit across all architectural, buyout, budget, and construction draw files in `/workspace/dataroom/`.

## Scope of Audit

1. **Architectural Geometry, Knoxville Sign Code & BZA Variance Audit:**
   - Extract the subject parcel's zoning district code and municipal attached/freestanding sign limits from the pre-permit Sign Code workbook, together with the primary building elevation dimensions and wall area cited in the Board of Zoning Appeals (BZA) variance filing.
   - Compute the exact dimensions and area (`SF`) of the vertical projecting blade sign from the architectural elevation drawings and vendor contracts, determine its square-footage excess above the per-sign attached wall limit, and audit the BZA variance letter's stated blade-sign-to-elevation percentage against the true arithmetic percentage.
2. **Roof Hoist Structural Engineering & Superseded Initial Contract Audit:**
   - Extract the individual and combined design weights (`lbs`) of the material hoist and blade sign evaluated under the architect's structural engineering additional services confirmation.
   - Audit the primary exterior sign manufacturer's superseded (`OUTDATED`) initial contract and deposit paid, evaluating its proposed freestanding monument signs against the four municipal freestanding sign limits in the Sign Code workbook:
     1. Maximum freestanding sign count per parcel/lot
     2. Maximum single freestanding sign area (`SF`)
     3. Maximum freestanding sign overall height (`ft`)
     4. Freestanding sign internal/contour illumination restriction
3. **Primary Exterior Sign Vendor Split-Order & Deposit Credit Audit:**
   - Trace how the superseded initial contract was restructured into two separate permanent signage orders—(a) the by-right externally illuminated channel-letter and single monument sign order, and (b) the variance-gated contour-lit blade sign order—reconciling executed change-order totals, waived residual balances, actual deposits paid via construction draws, deposits credited on the vendor's final invoices/change order, and any resulting over-credited deposit (unbilled vendor contract exposure).
4. **Multi-Ledger Signage Spend & Interim Budget-Tracker Reconciliation:**
   - Reconcile actual Exterior Signage and Interior Signage cash disbursements in the current as-of construction Draw Schedule against the latest in-period interim renovation budget tracker's vendor invoice tracking tab, identifying:
     - The interim budget tracker's reported Exterior Signage invoiced-to-date total, its contracted-total estimate, the overstatement of the tracker's invoiced-to-date total relative to actual Draw Schedule Exterior Signage disbursements, and the remaining gap between the tracker's contracted-total estimate and actual Draw Schedule disbursements.
     - Temporary north-elevation logo projection (`GoBo`) spend, prior-brand signage demolition spend, uncollected temporary signage size-reduction credit noted in the interim budget tracker, and signage costs booked outside the Signage budget lines (specifically front-desk sign installation billed under an interior general contractor direct invoice and exterior signage design billed under a branding consultant change order).

## Required Deliverable

Write a single valid JSON document to:

```text
/workspace/output/signage_zoning_and_buyout_audit.json
```

Round currency and area values to 2 decimal places (`blade_sign_width_ft` to 2–4 decimal places; percentages in percentage points, e.g., `2.5` for `2.5%`, to 3 decimal places for sub-1% ratios; positive unsigned dollar magnitudes for gaps, overstatements, credits, and over-credits):

```json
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
```
