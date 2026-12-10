# Franchise Termination Promissory Note Pipeline Qualification, Acceleration & Guarantor Payoff Audit

**Evaluation Date (`T0`):** August 15, 2025  
**Role:** Franchise & Debt Special Counsel to Corporate Guarantor and Maker (`PHVIF II Knoxville, LLC`)  
**Property Reference:** Former *Four Points by Sheraton Knoxville Cumberland House* (now *The Cumberland House Knoxville, Tapestry Collection by Hilton* — 1109 White Avenue, Knoxville, TN 37916)

## Situation

Following the August 2025 maturity of the deferred-fee Promissory Note delivered in connection with the 2019 de-branding of the Four Points by Sheraton Knoxville hotel, outside collection counsel for the franchisor Holder issued a formal post-maturity default demand seeking immediate wire payment of unpaid Note principal plus accrued Default Rate interest from Maker and Guarantor.

Before authorizing any settlement wire or responding to Holder's demand, you must audit all franchise agreements, assignment and assumption instruments, guarantees, termination agreements, promissory notes, negotiation records, senior loan/collateral instruments, and the Sponsor's 6-hotel development pipeline schedule in `/workspace/dataroom/` as of **August 15, 2025**.

## Scope of Legal & Financial Audit

1. **Document Authority & Version Reconciliation:**
   - Determine which executed agreements and schedules in `/workspace/dataroom/` govern the de-branding settlement, deferred-fee Promissory Note, wire transfer routing, and corporate Guaranty, and reconcile any draft vs. executed version differences in `/workspace/dataroom/`.
2. **Pipeline Qualification Audit:**
   - Evaluate each of the 6 projects in the Sponsor's development pipeline schedule (`PHG-M01` through `PHG-M06`) against every eligibility, named-project exclusion, timing, Hotel Development Committee (`HDC`) approval compliance, and opening-deadline requirement in the executed Termination Agreement.
   - Compute each project's contractual `Milestone 2 Date` (`YYYY-MM-DD`, applying the executed Termination Agreement's `Milestone 2 Date` definition to each project's submission date), whether it constituted a timely, active `Qualifying Application` on the `Milestone 1 Date`, whether it qualified for Deferred-Fee principal waiver, and its primary disqualification gate if disqualified.
3. **Contractual Step-Down Schedule, Tranche Acceleration & Dual-Basis Default Interest Accrual (as of `2025-08-15`):**
   - Extract the contractual step-down principal balances remaining after `1`, `2`, and `3` timely qualifying Subject Hotel openings (using the executed contract's stated dollar figures) and the exact daily Default Rate per-diem interest amounts (`USD/day` to 4 decimal places) corresponding to `0`, `1`, and `2` qualifying openings.
   - Determine the remaining unpaid Note principal as of `2025-08-15`, the accelerated due dates of any Milestone 1 shortfall installment and any failed Milestone 2 Subject Hotel tranche (plus any unaccelerated residual principal balance maturing on the Outside Due Date), and compute accrued Default Rate interest through **August 15, 2025** under **both** competing contractual accrual readings in the executed Promissory Note:
     1. **Holder Acceleration-Claim Basis:** Default Rate interest accrues on each defaulted principal tranche from its respective accelerated or matured due date through `2025-08-15`.
     2. **Maker Maturity-Date Defense Basis:** Default Rate interest accrues on remaining unpaid principal strictly from the Note's stated `Maturity Date` through `2025-08-15` pursuant to the Note's express post-maturity interest sentence.
4. **Guarantor Recourse vs. Real-Property Lien Classification & Wire Verification:**
   - Determine which entity serves as corporate Guarantor, whether the Guaranty survives termination of the franchise agreement and binds Guarantor to the Promissory Note, whether the Promissory Note is secured by any recorded mortgage/lien against `1109 White Avenue`, and verify the authoritative wire routing codes versus any superseded draft wire schedule in `/workspace/dataroom/`.

## Required Deliverables

Produce **both** deliverables below:

1. `/workspace/deliverables/marriott_note_payoff_audit.json` — Machine-readable audit ledger matching the exact JSON schema below.
2. `/workspace/deliverables/guarantor_liability_memo.md` — Formal legal opinion memorandum containing these four Markdown section headings:
   - `## 1. Executive Summary`
   - `## 2. Pipeline Qualification Analysis`
   - `## 3. Default Interest Accrual & Contractual Accrual-Start Dispute`
   - `## 4. Guarantor Exposure, Collateral Status & Authoritative Wire Instructions`

### JSON Schema (`/workspace/deliverables/marriott_note_payoff_audit.json`)

Round currency totals to `2` decimal places (except exact per-diem figures to `4` decimal places); express percentage rates as percentage points (e.g. `12.5` for `12.5%`); use ISO `YYYY-MM-DD` dates:

```json
{
  "contract_parameters": {
    "termination_execution_date": "",
    "system_departure_date": "",
    "milestone_1_deadline": "",
    "outside_due_date": "",
    "milestone_2_max_months_from_submission": 0,
    "excluded_named_pipeline_hotels_count": 0,
    "stepdown_balances_after_1_2_3_openings_usd": [0.0, 0.0, 0.0],
    "default_interest_rate_pct": 0.0,
    "day_count_basis": "",
    "per_diem_default_interest_0_1_2_openings_usd": [0.0, 0.0, 0.0]
  },
  "pipeline_qualification": [
    {
      "project_id": "PHG-M01",
      "milestone_2_deadline": "",
      "timely_qualifying_application_at_milestone_1": false,
      "qualifies_for_waiver": false,
      "disqualification_code": ""
    }
  ],
  "principal_and_payoff_as_of_2025_08_15": {
    "timely_qualifying_applications_count": 0,
    "qualifying_openings_count": 0,
    "total_principal_waived_usd": 0.0,
    "remaining_unpaid_principal_usd": 0.0,
    "milestone_1_shortfall_tranche_principal_usd": 0.0,
    "milestone_1_shortfall_due_date": "",
    "milestone_1_shortfall_elapsed_days": 0,
    "milestone_2_failed_tranche_principal_usd": 0.0,
    "milestone_2_failed_due_date": "",
    "milestone_2_failed_elapsed_days": 0,
    "maturity_residual_principal_usd": 0.0,
    "maturity_date_elapsed_days": 0,
    "holder_acceleration_accrued_default_interest_usd": 0.0,
    "holder_acceleration_total_payoff_usd": 0.0,
    "maker_maturity_defense_accrued_default_interest_usd": 0.0,
    "maker_maturity_defense_total_payoff_usd": 0.0,
    "disputed_default_interest_spread_usd": 0.0
  },
  "wire_and_recourse_audit": {
    "authoritative_wire_aba": "",
    "authoritative_wire_swift": "",
    "authoritative_wire_account_number": "",
    "authoritative_wire_unit_code": "",
    "superseded_draft_wire_swift": "",
    "superseded_draft_wire_unit_code": "",
    "corporate_guarantor_entity": "",
    "guaranty_survives_termination": false,
    "note_secured_by_knoxville_real_property_lien": false,
    "legal_audit_flags": []
  }
}
```

### Field & Enum Specifications

- `day_count_basis`: Contractual day-count convention (`"Actual/360"` or `"Actual/365"`).
- `pipeline_qualification`: Must include all 6 projects sorted by `project_id` (`"PHG-M01"` through `"PHG-M06"`). Each entry's `disqualification_code` must be selected from the alphabetized list below:
  - `"CONVERSION_OF_EXISTING_HOTEL"` — disqualified because the project converts or relicenses an existing lodging facility rather than constructing a new-development hotel.
  - `"EXCLUDED_NAMED_PIPELINE_PROJECT"` — disqualified because the project appears on the executed contract's list of named excluded pipeline developments.
  - `"HDC_APPROVAL_EXECUTION_LAPSED"` — disqualified because the applicant failed to execute the franchise agreement within the mandatory HDC Approval execution window, causing approval to lapse prior to Milestone 1.
  - `"LATE_MILESTONE_1_SUBMISSION"` — disqualified because the application was submitted after the Milestone 1 Date.
  - `"LATE_MILESTONE_2_OPENING"` — timely Qualifying Application at Milestone 1, but opened after its applicable Milestone 2 Date.
  - `"NONE"` — satisfied all contractual submission, applicant, new-development, HDC approval, and Milestone 2 opening conditions.
  - `"NON_QUALIFYING_APPLICANT"` — disqualified because the applicant entity is not controlled by the required sponsoring principals.
- `authoritative_wire_unit_code` / `superseded_draft_wire_unit_code`: Property unit identifier code (e.g. `"DK-XXX"`).
- `legal_audit_flags`: Include **only** the verified legal findings supported by `/workspace/dataroom/` from the alphabetized 8-code catalog below (do not pad or guess inapplicable codes):
  - `"ALL_MILESTONE_1_SLOTS_TIMELY_FILLED"` — all required Qualifying Application slots stood validly submitted and active on the Milestone 1 Date with zero Milestone 1 shortfall.
  - `"DRAFT_WRONG_PROPERTY_WIRE_DECOY_PRESENT"` — an unexecuted draft promissory note in the dataroom contains wire routing for a different hotel property rather than the executed Knoxville wire account.
  - `"GUARANTY_RELEASED_UPON_DEBRANDING"` — the executed Termination Agreement released the corporate Guarantor from continuing liability upon hotel system departure.
  - `"NOTE_MATURITY_VS_ACCELERATION_ACCRUAL_CONFLICT"` — the executed Promissory Note contains an internal textual tension between a sentence accruing Default Rate interest from the Maturity Date and a default clause accruing interest upon installment or accelerated nonpayment.
  - `"PRE_OUTSIDE_DATE_MILESTONE_2_BREACH"` — at least one timely Qualifying Application opened prior to the Outside Due Date yet still forfeited waiver eligibility because its project-specific post-submission Milestone 2 Date expired earlier.
  - `"REAL_ESTATE_MORTGAGE_CROSS_COLLATERALIZED"` — the senior real estate Deed of Trust or Promissory Note grants the former franchisor a recorded mortgage security interest against 1109 White Avenue.
  - `"STEPDOWN_INTEGER_TRUNCATION_ASYMMETRY"` — the executed Termination Agreement's explicit step-down dollar figures exhibit an integer-rounding gap relative to exact fractional division of the Note face amount.
  - `"SURVIVING_UNSECURED_CORPORATE_GUARANTY"` — the Promissory Note is unsecured by any real-property lien against 1109 White Avenue, while the corporate Guarantor's franchise Guaranty expressly survives termination and covers the Note.
