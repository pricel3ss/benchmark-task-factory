# Pre-Disposition Title, ALTA Survey, Recorded Easement, Litigation & Municipal Permit Scrub

**Evaluation Date (`T0`):** June 15, 2025  
**Role:** Real Estate M&A & Land Use Diligence Counsel to Seller (`PHVIF II Knoxville, LLC`)  
**Property:** *The Cumberland House Knoxville, Tapestry Collection by Hilton* (1109 White Avenue, Knoxville, TN 37916)

## Situation

Seller (`PHVIF II Knoxville, LLC`) is preparing its Purchase and Sale Agreement (`PSA`) disclosure schedules and curative title package ahead of launching an institutional disposition of *The Cumberland House Knoxville* as of **June 15, 2025**.

Before opening the buyer dataroom or warranting clean title, zoning compliance, franchise compliance, litigation history, and municipal permitting, you must perform a cross-modal legal, title, survey, and regulatory diligence scrub across all records in `/workspace/dataroom/`.

## Scope of Diligence Scrub

1. **Owner's Title Policy, ALTA/NSPS Land Title Survey, Area Reconciliations & Parking Status:**
   - Reconcile the issued Owner's Policy of Title Insurance, Title Commitments/Exceptions, Partner Zoning Report drafts and final report, ALTA/NSPS Land Title Survey drafts and final survey, and the 2023 executed bank Environmental Questionnaire.
   - Quantify the discrepancy between the Title Policy Schedule A rectangular deed acreage and the FINAL ALTA Survey / 2023 Environmental Questionnaire net measured site area (acres and square feet), as well as the gross building square footage divergence between the 2018 Partner Zoning Report and the 2023 Environmental Questionnaire.
   - Identify the City of Knoxville Board of Zoning Appeals (`BZA`) variance approval date, the FINAL ALTA Survey's stated legal-nonconforming deficient parking space count, and the amended and restated recorded instrument number of the insured Parcel 2 appurtenant parking easement.
2. **Recorded 2025 Access & Construction Easement Audit:**
   - Audit the 2025 recorded Access and Construction Easement Agreement in `/workspace/dataroom/` as of **June 15, 2025**, identifying its recorded instrument number, recording date, recording fee paid, stated expiration date, whether it is expired as of `T0`, whether its covenant clause declares covenants running with the land, and the exact Grantor entity short-name token appearing in the indemnity clause.
3. **Franchise Room-Count Compliance & Federal Litigation / Subpoena Audit:**
   - Reconcile the approved Guest Room count in the executed Hilton Tapestry Franchise Agreement against actual operating room inventory in the 2023 full-year hotel operating statement (`AVAILABLE ROOMS` divided by `365`).
   - Audit the federal guest civil-rights lawsuit in `/workspace/dataroom/` and compare General Counsel's draft and executed subpoena response letters against the closing record.
4. **Health Department, Municipal Sign/Liquor Permits & Classification Review:**
   - Audit the county health department notice on the hotel restaurant (notice date, repeated foodborne risk factor number, and statutory permit-revocation citation), any unclosed electrical sign permit from the municipal search, the 2018 pre-closing liquor license holder entity and interim management duration, liquor counsel's out-of-pocket license-fee disbursement request total, and classify each diligence item across the governing legal and municipal standards.

## Required Deliverables

Produce **both** deliverables below:

1. `/workspace/deliverables/seller_legal_diligence_matrix.json` — Machine-readable diligence audit matching the exact JSON schema below.
2. `/workspace/deliverables/curative_disclosure_memo.md` — Seller curative action & PSA disclosure schedule memorandum containing these four Markdown section headings:
   - `## 1. Title Policy, Survey Area Conflicts & Nonconforming Parking`
   - `## 2. Recorded 2025 Easement Audit & Curative Title Action`
   - `## 3. Franchise Guest-Room Inventory & Federal Litigation Disclosure`
   - `## 4. Health Department, Liquor/Sign Permits & Municipal Regulatory Review`

### JSON Schema (`/workspace/deliverables/seller_legal_diligence_matrix.json`)

Use exact numbers (`4` decimal places for Title Schedule A deed acres, `3` decimal places for measured survey/questionnaire acres, `2` decimal places for USD amounts, integers for square feet/rooms/spaces/days) and ISO `YYYY-MM-DD` dates:

```json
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
```

### Field & Enum Specifications

- `owners_title_policy_number`: Numeric policy identifier on the issued Owner's Policy.
- `federal_lawsuit_case_number`: Federal docket number in `D:YY-cv-NNNNN` format.
- `restaurant_revocation_statute`: Tennessee Code Annotated section cited for permit revocation (e.g. `"T.C.A. § XX-XX-XXX(x)"`).
- `disposition_classifications`: Map each of the 5 named items to **exactly one** classification string from the alphabetized 9-option catalog below:
  - `"ACTIVE_PERPETUAL_ENCUMBRANCE_REQUIRING_TITLE_ENDORSEMENT"`
  - `"COMPLIANT_NO_CURATIVE_ACTION_REQUIRED"`
  - `"ESSENTIAL_OPERATING_APPURTENANCE"`
  - `"EXPIRED_CLOUD_REQUIRING_RECORDED_RELEASE"`
  - `"INAPPLICABLE_MUNICIPAL_DECOY"`
  - `"MANDATORY_MUNICIPAL_HOTEL_PERMIT_DEFICIENCY"`
  - `"POST_ACQUISITION_BORROWER_TORT_EXPOSURE"`
  - `"PRE_ACQUISITION_SELLER_LIABILITY_WITH_GC_DATE_ERRATA"`
  - `"UNAPPROVED_ROOM_ADDITION_REQUIRING_FA_AMENDMENT"`
- `curative_flags`: Include **only** the verified legal/regulatory defects present in `/workspace/dataroom/` from the alphabetized 10-code diligence catalog below (do not pad or guess inapplicable codes):
  - `"ACTIVE_BUILDING_BOUNDARY_ENCROACHMENT"` — the FINAL ALTA Survey certifies structural building encroachments crossing neighboring fee parcel boundaries.
  - `"DEED_SURVEY_AND_BUILDING_AREA_DISCREPANCY"` — Title Policy rectangular deed acreage differs from net surveyed/questionnaire site acreage, and reported gross building square footage diverges across third-party and lender filings.
  - `"EXPIRED_EASEMENT_PERPETUAL_COVENANT_CONFLICT"` — a 2025 recorded construction/access easement expired prior to `T0`, yet asserts covenants running with the land alongside undefined capitalized terms and a misspelled Grantor entity token.
  - `"FEMA_SPECIAL_FLOOD_HAZARD_ZONE_EXPOSURE"` — the FINAL ALTA Survey Flood Zone certification places 1109 White Avenue inside a FEMA Special Flood Hazard Area requiring mandatory flood coverage.
  - `"LEGAL_NONCONFORMING_ONSITE_PARKING_DEFICIT"` — the FINAL ALTA Survey certifies an on-site parking count materially below current zoning requirements, leaving a legal-nonconforming parking deficit reliant on the Parcel 2 off-site parking easement.
  - `"REPEAT_PRIORITY_RESTAURANT_HEALTH_WARNING"` — a county health department repeat-priority violation notice warns that recurrence on the next routine inspection may initiate restaurant permit revocation proceedings.
  - `"RESIDENTIAL_SHORT_TERM_RENTAL_PERMIT_DEFICIENCY"` — commercial full-service hotel operations at 1109 White Avenue lack a required municipal Short-Term Rental Unit operating permit.
  - `"SUBPOENA_RESPONSE_ACQUISITION_DATE_ERROR"` — General Counsel's executed federal subpoena response states an erroneous hotel acquisition year contradicting the earlier draft response and recorded closing date.
  - `"UNAPPROVED_FRANCHISE_ROOM_COUNT_EXPANSION"` — operating financial statements reflect active guest room inventory exceeding the approved room count in the executed franchise agreement without a room-addition amendment.
  - `"UNCLOSED_LEGACY_ELECTRICAL_SIGN_PERMIT"` — municipal building records reflect an unclosed, expired electrical permit issued for prior-brand exterior signage.
