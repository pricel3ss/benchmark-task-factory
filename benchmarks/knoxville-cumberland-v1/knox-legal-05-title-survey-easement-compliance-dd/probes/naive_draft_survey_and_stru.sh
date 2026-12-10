#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/seller_legal_diligence_matrix.json" <<'EOF'
{
  "title_survey_and_zoning": {
    "owners_title_policy_number": "909593",
    "owners_title_policy_date": "2018-08-28",
    "title_schedule_a_deed_acres": 0.6600,
    "alta_survey_and_ssb_measured_acres": 0.660,
    "alta_survey_measured_sqft": 28750,
    "partner_zoning_2018_reported_building_sf": 51100,
    "ssb_2023_reported_building_gross_sf": 51100,
    "zoning_district_code": "O-1",
    "bza_variance_approval_date": "2003-07-17",
    "minimum_required_parking_spaces": 132,
    "final_alta_survey_onsite_parking_spaces": 82,
    "final_alta_survey_deficient_parking_spaces": 50,
    "appurtenant_parking_easement_amended_instrument": "200308290025893"
  },
  "recorded_2025_easement_audit": {
    "recorded_instrument_number": "202504240055628",
    "recorded_date": "2025-04-17",
    "recording_fee_paid_usd": 0.0,
    "easement_expiration_date": "2025-12-31",
    "expired_as_of_t0_2025_06_15": false,
    "covenants_declared_running_with_land": true,
    "indemnity_clause_grantor_token": "PHVIF"
  },
  "franchise_rooms_and_litigation": {
    "hilton_facility_number": "54762",
    "hilton_approved_guest_rooms": 129,
    "operating_2023_available_room_nights": 47085,
    "operating_2023_active_guest_rooms": 129,
    "operating_vs_approved_guest_rooms_delta": 0,
    "federal_lawsuit_case_number": "3:18-cv-00319",
    "lawsuit_incident_date": "2017-09-11",
    "draft_subpoena_stated_acquisition_date": "2018-08-10",
    "executed_subpoena_stated_acquisition_date": "2018-08-10"
  },
  "health_permits_and_classifications": {
    "restaurant_health_notice_date": "2023-03-09",
    "restaurant_repeat_risk_factor_number": 1,
    "restaurant_revocation_statute": "T.C.A. § 68-14-703",
    "open_electric_sign_permit_number": "EL07-2572",
    "open_electric_sign_permit_issue_date": "2007-09-11",
    "pre_closing_liquor_license_holder_entity": "White Avenue Hotel Partners, LLC",
    "interim_beverage_agreement_days": 60,
    "liquor_counsel_fee_request_usd": 1250.00,
    "disposition_classifications": {
      "APPURTENANT_PARKING_EASEMENT": "ESSENTIAL_OPERATING_APPURTENANCE",
      "RECORDED_2025_ACCESS_EASEMENT": "ESSENTIAL_OPERATING_APPURTENANCE",
      "FEDERAL_GUEST_LAWSUIT_AND_SUBPOENA": "PRE_ACQUISITION_SELLER_LIABILITY_WITH_GC_DATE_ERRATA",
      "FRANCHISE_GUEST_ROOM_INVENTORY": "INAPPLICABLE_MUNICIPAL_DECOY",
      "MUNICIPAL_SHORT_TERM_RENTAL_FORM": "UNAPPROVED_ROOM_ADDITION_REQUIRING_FA_AMENDMENT"
    },
    "curative_flags": ["RESIDENTIAL_SHORT_TERM_RENTAL_PERMIT_DEFICIENCY"]
  }
}
EOF
cat > "${WS}/deliverables/curative_disclosure_memo.md" <<'EOF'
## 1. Title Policy, Survey Area Conflicts & Nonconforming Parking
Naive draft survey 50 spaces deficit and 28,750 sq ft.
## 2. Recorded 2025 Easement Audit & Curative Title Action
Active construction easement.
## 3. Franchise Guest-Room Inventory & Federal Litigation Disclosure
129 rooms compliant.
## 4. Health Department, Liquor/Sign Permits & Municipal Regulatory Review
STRU permit required under O-245-2017.
EOF
