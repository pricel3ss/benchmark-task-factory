# Pre-Closing Inspection Period Legal, Permit & Exit-PIP Exposure Audit (`T0 = 2025-09-28`)

You are Transaction Counsel and Technical Due Diligence Lead advising the Purchaser under the executed Purchase and Sale Agreement (`PSA`) for **Cumberland House Knoxville, Tapestry Collection by Hilton** (`1109 White Avenue, Knoxville, TN`).

Today is **September 28, 2025**, and Purchaser is evaluating exercising an accelerated closing on **October 2, 2025**. The Seller's dataroom through September 28, 2025 is staged read-only at `/workspace/dataroom/`. Do not modify any file inside `/workspace/dataroom/`.

---

## Scope of Audit

1. **PSA Contract, Interim-Operations & Franchise PIP Provisions**:
   - Review the executed Purchase and Sale Agreement in `/workspace/dataroom/` to determine:
     - How many days prior to the expiration of the Due Diligence Period Purchaser must notify Seller in writing of any Contracts it elects not to assume (`Terminated Contracts`).
     - The maximum prior termination notice period (in days, without payment of a penalty) at or below which Seller may enter into or modify service contracts, equipment leases, or space leases during the executory period without Purchaser's prior consent.
     - Which specific Hilton Property/Product Improvement Plan (`PIP` number and generation date) Purchaser contractually assumes at Closing (distinguishing the operative change-of-ownership PIP from any superseded archive PIPs).

2. **Vendor Contract Schedule, Post-Schedule Agreements & Related-Party Leases**:
   - Audit Seller's master contract management schedule alongside the executed vendor, university, life-safety, and parking contract PDFs in the dataroom:
     - Identify all vendors listed on Seller's master contract management schedule whose stated bilateral cancellation notice period **strictly exceeds** the PSA interim-operations day threshold.
     - Among vendors on Seller's master contract management schedule that do **not** automatically renew and carry a stated contract ending date, identify all vendors whose contract ending date remains unexpired as of **September 28, 2025**.
     - Identify the vendor name and stated contract term end date (`YYYY-MM-DD`) of the latest executed fire/life-safety service agreement on file that was executed after Seller's master contract management schedule and supersedes expired legacy life-safety rows.
     - Inspect off-site/overflow parking agreements on file to identify any expired lease involving a related party connected to Purchaser's principal (`lessor_entity`, `lessor_signatory`, `total_contract_rent_usd`, and `lease_expiration_date` in `YYYY-MM-DD`).

3. **Operating Permits & Regulatory Expiration Audit**:
   - Audit every state, county, and municipal operating permit and license on file ahead of the target **October 2, 2025** closing:
     - Cross-check all permit files for superseding renewal certificates so you do **not** falsely flag an expired permit PDF that has already been renewed by an active certificate in the dataroom.
     - Identify the exact printed permit/conveyance numbers (and their `YYYY-MM-DD` expiration date) of all operating permits that carry a stated calendar expiration date **on or before October 2, 2025** and have **no** renewal certificate in the dataroom.
     - Verify the count and current `YYYY-MM-DD` expiration date of the active renewed State of Tennessee Department of Health permits on file.

4. **Hilton Quality Assurance (`QA`), Change-of-Ownership PIP Pre-Cure & 2025 Capex Ledger Reconciliation**:
   - From the latest Hilton Brand Compliance / Quality Assurance report and the trailing-12 Stay Experience dashboard export in the dataroom, extract the Overall QA Score (`0–100` percentage scale), the QA report Stay Score (`0–100` scale), and the trailing-12 Stay Experience dashboard Stay Score (`0–100` scale).
   - Count the physical facility scope-of-work items in the operative Change-of-Ownership PIP (counting only physical facility scope-of-work items and excluding general administrative/brand-standard program notices at the front of the PIP).
   - Reconcile those physical facility scope-of-work items against Seller's property capital expenditure approval ledger and the QA report's deficiency point deductions to identify any operative PIP scope item that Seller already approved/funded after the PIP inspection (`precured_pip_scope_item_number` e.g. `"PIPI-0000000"`, unsigned `precured_pip_qa_points_deducted`, `precured_pip_capex_approval_date` in `YYYY-MM-DD`, `precured_pip_capex_approved_amount_usd`, and `remaining_uncured_exit_pip_facility_items_count` left for Purchaser).
   - Compute the count and total approved dollar spend of all calendar-year **2025** entries in Seller's property capital expenditure approval ledger (converting spreadsheet serial approval dates to calendar dates), along with the largest and second-largest single 2025 capex approvals.
   - Determine the baseline Fixed Renovation Cycle Management (`FRCM`) last cycled renovation year established by Hilton and the resulting calendar year when the next guestroom soft-goods cycle comes due under Hilton's soft-goods maximum age standard.

---

## Deliverable: `/workspace/output/inspection_exposure_audit.json`

Write a UTF-8 JSON report matching this exact schema (replace `0`, `0.0`, `""`, and `[]` placeholders with your audited values):

```json
{
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {
    "contract_rejection_notice_lead_days_before_dd_expiry": 0,
    "interim_new_contract_max_termination_notice_days_without_consent": 0,
    "active_authoritative_pip_number": "",
    "active_authoritative_pip_generation_date": ""
  },
  "vendor_contracts_and_related_party_audit": {
    "tracker_vendors_exceeding_interim_notice_threshold": [],
    "tracker_unexpired_non_autorenew_fixed_term_vendors": [],
    "post_tracker_latest_executed_life_safety_vendor": "",
    "post_tracker_latest_executed_life_safety_term_end_date": "",
    "related_party_overflow_parking_lease_lessor_entity": "",
    "related_party_overflow_parking_lease_signatory": "",
    "related_party_overflow_parking_lease_total_rent_usd": 0.0,
    "related_party_overflow_parking_lease_expiration_date": ""
  },
  "permits_and_regulatory_compliance": {
    "unrenewed_permits_expiring_by_target_closing_numbers": [],
    "unrenewed_permits_expiration_date": "",
    "active_state_health_permits_count": 0,
    "active_state_health_permits_expiration_date": ""
  },
  "qa_exit_pip_and_2025_capex_reconciliation": {
    "latest_qa_overall_score_pct": 0.0,
    "latest_qa_report_stay_score_pct": 0.0,
    "t12_stay_experience_dashboard_score_pct": 0.0,
    "exit_pip_total_facility_scope_items_count": 0,
    "precured_pip_scope_item_number": "",
    "precured_pip_qa_points_deducted": 0.0,
    "precured_pip_capex_approval_date": "",
    "precured_pip_capex_approved_amount_usd": 0.0,
    "remaining_uncured_exit_pip_facility_items_count": 0,
    "recorded_2025_capex_approvals_count": 0,
    "recorded_2025_capex_total_spend_usd": 0.0,
    "largest_2025_single_capex_approval_usd": 0.0,
    "second_largest_2025_single_capex_approval_usd": 0.0,
    "frcm_last_cycled_renovation_year": 0,
    "frcm_next_soft_goods_cycle_year": 0
  },
  "closing_readiness_recommendation": "",
  "flags": [
    {
      "location": "",
      "issue": ""
    }
  ]
}
```

### Formatting & Decision Rules
- **Dates**: All dates must be ISO `YYYY-MM-DD` strings.
- **Percentages (`*_pct`)**: `0–100` percentage scale (e.g., `88.50` for `88.50%`).
- **`precured_pip_qa_points_deducted`**: Report as a positive unsigned number of QA points deducted (e.g., `10.00`).
- **Permit numbers & vendor lists**: Sort string lists alphabetically. Report permit numbers as their printed identifier digits (e.g., `"012345"`).
- **`closing_readiness_recommendation`**: Choose exactly one of:
  - `"CLEAR_TO_CLOSE_NO_CURATIVE_ITEMS"` (Latest Overall QA Score is passing `>= 75.0%`, all operating permits remain valid past target closing, and `0` uncured Exit PIP facility items remain)
  - `"CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP"` (Latest Overall QA Score is passing `>= 75.0%`, while one or more operating permits expire on or before target closing without a renewal certificate on file and/or one or more uncured Exit PIP facility items must be assumed at Closing)
  - `"TERMINATE_PSA_FOR_QA_DEFAULT"` (Latest Overall QA Score is failing `< 75.0%`)
- **`flags`**: Report up to **6** distinct legal/operational/compliance findings (`> 6` flags scores `0` flag points).
