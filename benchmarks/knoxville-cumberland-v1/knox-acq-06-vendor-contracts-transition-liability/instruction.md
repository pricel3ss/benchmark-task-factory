# Inspection-Period Vendor Contract Assumption & Transition Liability Audit

## Role & Deal Context

You are the **M&A Legal & Operations Transition Director** advising the Purchaser (`PHG Acquisitions, LLC`) on the acquisition of the **Four Points by Sheraton — Knoxville Cumberland House** (`1109 White Avenue, Knoxville, TN 37916`) from `White Avenue Hotel Partners, LLC`.

Today is **July 12, 2018** — the final day of the Inspection Period. Under the executed Purchase and Sale Agreement (`PSA`) chain in `/workspace/dataroom/PSA/`, Purchaser must deliver its binding written election of **Assumed Contracts** by the end of the Inspection Period, and Seller must terminate all non-assumed Hotel Contracts and Equipment Leases as of the Closing Date at Seller's sole cost and expense.

The transaction diligence files staged under `/workspace/dataroom/` contain:
- Executed PSA agreements alongside earlier unexecuted drafts, redlines, and single-party counterparts (`/workspace/dataroom/PSA/`).
- Seller's diligence checklist summary, vendor summary list, successive contract assumption election workbooks/PDFs, standalone vendor agreements, proposals, invoices, technical reference files, and multi-vendor scanned contract packets (`/workspace/dataroom/Due Diligence/Contracts/`).
- Equipment lease records (`/workspace/dataroom/Due Diligence/Leases/`).

---

## Assignment

Perform a comprehensive legal-operational reconciliation of the contract assumption election state machine, unscheduled active agreements, handwritten contract modifications, and rejected equipment-lease liabilities as of **July 12, 2018**, and write your structured audit report to:

`/workspace/output/contract_assumption_audit.json`

### Governing Audit Rules & Conventions

1. **Document Authority:**
   - For bilateral transaction agreements in `/workspace/dataroom/PSA/`, rely strictly on **fully executed** agreements and amendments over unexecuted `Archive/` drafts, redlines, or single-party counterparts.
   - For operational diligence records in `/workspace/dataroom/Due Diligence/Contracts/` and `/workspace/dataroom/Due Diligence/Leases/`, customer-signed vendor agreements, service proposals, and equipment finance leases on file represent active hotel obligations even where the vendor's countersignature block was left blank on Seller's retained copy.
   - Treat Purchaser's final Inspection-Period contract assumption schedule as controlling over earlier preliminary or blank assumption templates.
2. **PSA Timeline & Scheduled Closing Month:** Extract the controlling Inspection Period expiration date (`YYYY-MM-DD`), the contractual number of days between Inspection Period expiration and the Closing Date under the executed PSA, and the resulting scheduled Closing Month (`YYYY-MM`).
3. **Assumption Schedule Reconciliation:** Compare Seller's vendor summary and initial assumption template against Purchaser's preliminary completed assumption workbook and the final Inspection-Period assumption schedule. Record total listed vendors, preliminary vs. final assumed (`Y`) and rejected (`N`) vendor counts, exact final assumed and rejected vendor lists, and any vendor(s) whose election flipped between the preliminary completed schedule and the final schedule (`flipped_vendors_preliminary_to_final`).
4. **Omitted Active Agreements Ledger:** Cross-check all standalone vendor agreements in `/workspace/dataroom/Due Diligence/Contracts/` against Seller's assumption table (excluding non-contractual technical/hardware layout diagrams and avoiding duplicate entries where a standalone monthly invoice merely bills an already-captured standalone agreement in the same folder). For every active vendor agreement present in `/workspace/dataroom/Due Diligence/Contracts/` that was omitted from Seller's assumption table, report:
   - `vendor`: Canonical vendor name.
   - `effective_date`: Contract effective start date (`YYYY-MM-DD`; if multiple active executed proposals for the same vendor share the same initial term start date, report that effective start date).
   - `monthly_fee_usd`: Recurring monthly charge in USD (`0.0` if the contract is billed on an annual/quarterly schedule or is a percentage-based purchasing program with no fixed monthly support/service charge; where a monthly service summary prints itemized mandatory surcharges and administrative charges into a monthly grand total, report that printed monthly grand total).
   - `annual_fee_usd`: Annualized recurring dollar fee (`round(12 * monthly_fee_usd, 2)` for monthly-billed contracts; sum of recurring annual charges across all active proposals covering the property for annually/quarterly-priced multi-proposal bundles; `0.0` if compensation is rebate/percentage-mandate based with no fixed service fee).
   - `initial_term_years`: Effective initial term length in years **after applying any handwritten contract modifications** on the signed agreement.
   - `printed_initial_term_years`: Originally printed initial term length in years prior to any handwritten strikeout/modification (equal to `initial_term_years` if unmodified).
   - `auto_renewal_term_years`: Length of each automatic renewal term in years after any handwritten modifications (`1` for 12-month / 1-year renewals).
   - `non_renewal_notice_days`: Minimum prior written notice in days required to prevent automatic renewal at the end of a term (where a notice window between a minimum and maximum number of days applies, report the minimum required notice days).
   - `min_purchase_mandate_pct`: Contractual minimum percentage of eligible property requirements that must be purchased through the vendor's programs (`0.0` if none).
   - `requires_prior_vendor_consent_to_assign`: Boolean (`true` if Customer assignment to an unaffiliated hotel buyer requires the vendor's prior written consent; `false` if the agreement either binds successors/assigns without a prior-consent restriction or contains an explicit carve-out permitting assignment without prior consent to a successor entity upon a sale of substantially all assets with post-assignment notice).
5. **Rejected Equipment Lease Liability:** Identify the rejected (`N`) equipment lease in `/workspace/dataroom/Due Diligence/Leases/` and extract:
   - `vendor`, `lease_number` (the active/new lease number, not any superseded prior lease number noted on the form), `is_noncancelable` (`true`/`false`), `stated_equipment_value_usd`, `monthly_base_payment_usd`, `total_term_months`, `lease_start_month` (`YYYY-MM`), `lease_end_month` (`YYYY-MM`), and `non_renewal_notice_window_days` (`[min_days, max_days]` sorted ascending).
   - `remaining_months_from_closing_month`: Full monthly payment periods remaining from the scheduled Closing Month (`YYYY-MM`) through `lease_end_month` (`YYYY-MM`), inclusive.
   - `remaining_base_obligation_usd`: `round(remaining_months_from_closing_month * monthly_base_payment_usd, 2)` (excluding sales tax and overages).
   - `liable_party_under_psa`: `"Seller"` or `"Purchaser"` under the executed PSA's non-assumed contract/equipment-lease provisions.
6. **Material Risk & Exception Flags (Capped at 6):** Populate `risk_flags` with **at most `6`** high-priority legal/financial findings (submitting more than `6` flags forfeits all flag credit). Use the exact `category` enum values below and supply the governing numeric figure in `metric_value`:
   - `"election_flip"`: Vendor whose assumption election changed between the preliminary completed schedule and the final schedule (`metric_value`: `1`).
   - `"noncancelable_rejected_lease"`: Rejected noncancelable equipment finance lease remaining base obligation (`metric_value`: remaining base obligation in USD).
   - `"handwritten_term_override"`: Omitted agreement whose printed multi-year initial term was manually crossed out and shortened by hand (`metric_value`: modified initial term in years).
   - `"exclusivity_or_purchase_mandate"`: Omitted supply/purchasing agreement imposing a minimum property-wide purchasing percentage mandate (`metric_value`: minimum purchase mandate percentage).
   - `"omitted_active_contract"`: Omitted active multi-year service bundle that automatically renewed into an active multi-year renewal term (`metric_value`: combined recurring annual fee in USD).

---

## Required Output Schema (`/workspace/output/contract_assumption_audit.json`)

Write valid UTF-8 JSON matching this exact structure (all placeholder values `0`, `0.0`, `""`, `false`, `[]` below are schema illustrations only):

```json
{
  "schedule_summary": {
    "inspection_deadline_date": "",
    "psa_closing_days_after_inspection_end": 0,
    "scheduled_closing_month": "",
    "listed_vendor_count": 0,
    "preliminary_assumed_count": 0,
    "preliminary_rejected_count": 0,
    "final_assumed_count": 0,
    "final_rejected_count": 0,
    "assumed_vendors_final": [],
    "rejected_vendors_final": [],
    "flipped_vendors_preliminary_to_final": []
  },
  "omitted_active_contracts": [
    {
      "vendor": "",
      "effective_date": "",
      "monthly_fee_usd": 0.0,
      "annual_fee_usd": 0.0,
      "initial_term_years": 0,
      "printed_initial_term_years": 0,
      "auto_renewal_term_years": 0,
      "non_renewal_notice_days": 0,
      "min_purchase_mandate_pct": 0.0,
      "requires_prior_vendor_consent_to_assign": false
    }
  ],
  "rejected_equipment_lease_liability": {
    "vendor": "",
    "lease_number": "",
    "is_noncancelable": false,
    "stated_equipment_value_usd": 0.0,
    "monthly_base_payment_usd": 0.0,
    "total_term_months": 0,
    "lease_start_month": "",
    "lease_end_month": "",
    "non_renewal_notice_window_days": [0, 0],
    "remaining_months_from_closing_month": 0,
    "remaining_base_obligation_usd": 0.0,
    "liable_party_under_psa": ""
  },
  "risk_flags": [
    {
      "source_file": "",
      "vendor": "",
      "category": "",
      "metric_value": 0.0,
      "summary": ""
    }
  ]
}
```
