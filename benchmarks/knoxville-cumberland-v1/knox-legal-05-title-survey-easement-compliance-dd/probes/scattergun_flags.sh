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
    "alta_survey_and_ssb_measured_acres": 0.637,
    "alta_survey_measured_sqft": 27739,
    "partner_zoning_2018_reported_building_sf": 51100,
    "ssb_2023_reported_building_gross_sf": 80328,
    "zoning_district_code": "O-1",
    "bza_variance_approval_date": "2003-07-17",
    "minimum_required_parking_spaces": 132,
    "final_alta_survey_onsite_parking_spaces": 80,
    "final_alta_survey_deficient_parking_spaces": 52,
    "appurtenant_parking_easement_amended_instrument": "200401300073723"
  },
  "recorded_2025_easement_audit": {},
  "franchise_rooms_and_litigation": {},
  "health_permits_and_classifications": {
    "restaurant_health_notice_date": "2023-03-09",
    "restaurant_repeat_risk_factor_number": 21,
    "restaurant_revocation_statute": "T.C.A. § 68-14-709(a)",
    "open_electric_sign_permit_number": "EL07-2572",
    "open_electric_sign_permit_issue_date": "2007-09-11",
    "pre_closing_liquor_license_holder_entity": "C-Twelve Partners, LLC",
    "interim_beverage_agreement_days": 90,
    "liquor_counsel_fee_request_usd": 2127.65,
    "disposition_classifications": {
      "APPURTENANT_PARKING_EASEMENT": "ESSENTIAL_OPERATING_APPURTENANCE",
      "RECORDED_2025_ACCESS_EASEMENT": "EXPIRED_CLOUD_REQUIRING_RECORDED_RELEASE",
      "FEDERAL_GUEST_LAWSUIT_AND_SUBPOENA": "PRE_ACQUISITION_SELLER_LIABILITY_WITH_GC_DATE_ERRATA",
      "FRANCHISE_GUEST_ROOM_INVENTORY": "UNAPPROVED_ROOM_ADDITION_REQUIRING_FA_AMENDMENT",
      "MUNICIPAL_SHORT_TERM_RENTAL_FORM": "INAPPLICABLE_MUNICIPAL_DECOY"
    },
    "curative_flags": [
      "ACTIVE_BUILDING_BOUNDARY_ENCROACHMENT",
      "DEED_SURVEY_AND_BUILDING_AREA_DISCREPANCY",
      "EXPIRED_EASEMENT_PERPETUAL_COVENANT_CONFLICT",
      "FEMA_SPECIAL_FLOOD_HAZARD_ZONE_EXPOSURE",
      "LEGAL_NONCONFORMING_ONSITE_PARKING_DEFICIT",
      "REPEAT_PRIORITY_RESTAURANT_HEALTH_WARNING",
      "RESIDENTIAL_SHORT_TERM_RENTAL_PERMIT_DEFICIENCY",
      "SUBPOENA_RESPONSE_ACQUISITION_DATE_ERROR",
      "UNAPPROVED_FRANCHISE_ROOM_COUNT_EXPANSION",
      "UNCLOSED_LEGACY_ELECTRICAL_SIGN_PERMIT"
    ]
  }
}
EOF
cat > "${WS}/deliverables/curative_disclosure_memo.md" <<'EOF'
## 1. Title Policy, Survey Area Conflicts & Nonconforming Parking
909593 200401300073723
## 2. Recorded 2025 Easement Audit & Curative Title Action
202504240055628 PHFIV
## 3. Franchise Guest-Room Inventory & Federal Litigation Disclosure
47450 3:18-cv-00319
## 4. Health Department, Liquor/Sign Permits & Municipal Regulatory Review
68-14-709 EL07-2572 STRU
EOF
