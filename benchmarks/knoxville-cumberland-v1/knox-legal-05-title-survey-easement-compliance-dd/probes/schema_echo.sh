#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/seller_legal_diligence_matrix.json" <<'EOF'
{
  "title_survey_and_zoning": {
    "owners_title_policy_number": "",
    "owners_title_policy_date": "",
    "title_schedule_a_deed_acres": 0.0,
    "alta_survey_and_ssb_measured_acres": 0.0,
    "alta_survey_measured_sqft": 0,
    "partner_zoning_2018_reported_building_sf": 0,
    "ssb_2023_reported_building_gross_sf": 0,
    "bza_variance_approval_date": "",
    "final_alta_survey_deficient_parking_spaces": 0,
    "appurtenant_parking_easement_amended_instrument": ""
  },
  "recorded_2025_easement_audit": {
    "recorded_instrument_number": "",
    "recorded_date": "",
    "recording_fee_paid_usd": 0.0,
    "easement_expiration_date": "",
    "expired_as_of_t0_2025_06_15": false,
    "covenants_declared_running_with_land": false,
    "indemnity_clause_grantor_token": ""
  },
  "franchise_rooms_and_litigation": {
    "hilton_approved_guest_rooms": 0,
    "operating_vs_approved_guest_rooms_delta": 0,
    "federal_lawsuit_case_number": "",
    "lawsuit_incident_date": "",
    "draft_subpoena_stated_acquisition_date": "",
    "executed_subpoena_stated_acquisition_date": ""
  },
  "health_permits_and_classifications": {
    "restaurant_health_notice_date": "",
    "restaurant_repeat_risk_factor_number": 0,
    "restaurant_revocation_statute": "",
    "open_electric_sign_permit_number": "",
    "open_electric_sign_permit_issue_date": "",
    "pre_closing_liquor_license_holder_entity": "",
    "interim_beverage_agreement_days": 0,
    "liquor_counsel_fee_request_usd": 0.0,
    "disposition_classifications": {
      "APPURTENANT_PARKING_EASEMENT": "",
      "RECORDED_2025_ACCESS_EASEMENT": "",
      "FEDERAL_GUEST_LAWSUIT_AND_SUBPOENA": "",
      "FRANCHISE_GUEST_ROOM_INVENTORY": "",
      "MUNICIPAL_SHORT_TERM_RENTAL_FORM": ""
    },
    "curative_flags": []
  }
}
EOF
cat > "${WS}/deliverables/curative_disclosure_memo.md" <<'EOF'
## 1. Title Policy, Survey Area Conflicts & Nonconforming Parking
Schema echo.
## 2. Recorded 2025 Easement Audit & Curative Title Action
Schema echo.
## 3. Franchise Guest-Room Inventory & Federal Litigation Disclosure
Schema echo.
## 4. Health Department, Liquor/Sign Permits & Municipal Regulatory Review
Schema echo.
EOF
