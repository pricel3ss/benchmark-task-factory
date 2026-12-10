# Pre-Closing Escrow Settlement, Tax Proration & Senior Payoff Construct — Cumberland House Knoxville

**As-of Date:** October 1, 2025  
**Role:** Vice President of Transaction Closing & Asset Management representing Seller (`PHVIF II Knoxville, LLC`)  
**Property:** Cumberland House Knoxville, Tapestry Collection by Hilton (`1109 White Avenue, Knoxville, TN 37916`)

## Situation & Closing Premise

Purchaser has exercised its contractual option to close early tomorrow, **October 2, 2025**, prior to expiration of the contractual inspection period. Because escrow funding and wire release are scheduled after the senior lender's afternoon wire cutoff on October 2, 2025, Seller's senior loan payoff wire will be credited by the lender on **October 3, 2025**.

Before the escrow agent circulates its final settlement statement, examine the dataroom in `/workspace/dataroom/` and deliver:

1. **`/workspace/output/closing_settlement_workpaper.xlsx`** — a live, formula-driven settlement workbook built from `/workspace/templates/Settlement_Workpaper_Template.xlsx` (preserving the `Settlement` tab structure, all pre-populated drivers/schedules, and live Excel formulas on all calculated rows).
2. **`/workspace/output/pre_closing_settlement_schedule.json`** — a structured pre-closing settlement and curative audit report matching the exact schema below.

*(Note: Hotel operational working-capital prorations for guest ledgers, inventories, and vendor service contracts are being finalized separately for Schedule A and are excluded from this pre-operational settlement construct.)*

---

## Accounting & Contractual Conventions

1. **Document Authority Hierarchy:** Establish governing terms from executed agreements, loan modifications, tax statements, and lender quotes over draft redlines, expired commitments, or internal summary memos. Where an internal deal summary conflicts with an executed contract, apply the executed contract and quantify the dollar commission variance against the internal memo.
2. **Consideration Allocation & Tennessee Recordation Tax:** Under the purchase agreement's tax-allocation clause, apply Seller's proposed IRC Section 1060 personal property / FF&E schedule (pre-populated in `Settlement!C15`) against the Gross Purchase Price (`Settlement!C13`) to compute Real Property consideration (`Settlement!C14`). Compute Tennessee recordation/transfer tax (`Settlement!C16`, rounded to 2 decimal places) on Real Property consideration using the rate driver in `Settlement!C11`, and reflect contractual payer responsibility when computing Seller's pre-operational net proceeds (`Settlement!C41` must deduct only Seller-borne debits: property tax proration debit, authoritative brokerage commission, and total senior loan payoff wire).
3. **Cut-Off Date & 2025 Property Tax Prorations:** Determine the contractual proration Cut-Off Date (`Settlement!C7`) and inclusive Seller tax proration days from January 1, 2025 through the Cut-Off Date (`Settlement!C8`) as live date-serial formulas driven by `Settlement!C5:C6`. Because 2025 tax bills have not yet been issued as of October 1, 2025, prorate each of the four tax accounts (`Knox County Real Estate`, `City of Knoxville Real Estate`, and the two pre-populated 2024 personal property roll confirmations in `Settlement!C22:C23`) on their 2024 annual tax basis rounded to 2 decimal places:
   - For the primary City of Knoxville Real Estate row (`Settlement!C21` and `D21`, feeding total `C24` and `D24`), use the **early-payment discounted** 2024 City real estate amount reflecting Seller's October payment practice.
   - Report the undiscounted 2024 gross City base levy and its prorated equivalent separately on the memo row (`Settlement!C25` and `D25`).
4. **Workbook Formula Integrity & Rate Units:** Every cell designated `"Live formula"` in Column `E` of `Settlement_Workpaper_Template.xlsx` (`C7`, `C8`, `C14`, `C16`, `D20:D25`, `C24`, `C28`, `C30`, `C34`, `C38`, `C39`, `C41`; `C36` may be either the quoted per-diem input or a live Actual/360 formula) must contain a live Excel formula rather than a hardcoded constant, and cached formula values must be recalculated (`xl recalc ... --write`; see `/workspace/tools/README.md`). Express all rate fields (`*_rate_decimal`) as decimal fractions (e.g., `0.0500` for `5.00%`).

---

## Deliverable 1: Workbook Cell Map (`/workspace/output/closing_settlement_workpaper.xlsx`)

Copy `/workspace/templates/Settlement_Workpaper_Template.xlsx` to `/workspace/output/closing_settlement_workpaper.xlsx` and complete sheet `Settlement` (keep pre-populated values in `C5`, `C6`, `C9`, `C10`, `C11`, `C15`, `C22`, `C23` and all Column `B`/`E` labels intact):

| Cell(s) | Entry Rule |
|---|---|
| `C7`, `C8` | Live formulas: Proration Cut-Off Date serial and Seller Tax Proration Days |
| `C13` | Numeric input: Gross Purchase Price ($) |
| `C14`, `C16` | Live formulas: Real Property Consideration Allocation ($) and Tennessee Recordation Transfer Tax ($) |
| `C17`, `C18` | Numeric inputs: Initial Earnest Money Deposit funded in escrow ($) and Post-Inspection Additional Deposit amount ($) |
| `C20`, `C21` | Numeric inputs: 2024 Annual County RE Tax ($) and Early-Pay Discounted City RE Tax ($) |
| `D20:D23` | Live formulas: Prorated Seller Tax Debits ($) rounded to 2 decimals |
| `C24`, `D24` | Live formulas: Total 2024 Annual Tax Basis ($) and Total Seller Tax Proration Debit ($) |
| `C25`, `D25` | `C25` numeric input (2024 Gross City RE Base Levy); `D25` live formula (Gross Prorated Alternative) |
| `C27`, `C29` | Numeric inputs: Authoritative Brokerage Commission Rate and Internal Memo Commission Rate (decimal fractions) |
| `C28`, `C30` | Live formulas: Authoritative Brokerage Commission ($) and Commission Variance vs. Internal Memo ($) |
| `C32`, `C33` | Numeric inputs: Senior Loan Principal Balance ($) and Accrued Interest through Quote Effective Date ($) |
| `C34` | Live formula: Quoted Payoff Total as of Quote Effective Date ($) |
| `C35`, `C37` | Numeric inputs: Applicable Senior Loan Fixed Annual Rate and Prepayment Make-Whole Fee Rate (decimal fractions) |
| `C36` | Daily Per-Diem Interest ($): quoted input or live Actual/360 formula |
| `C38`, `C39` | Live formulas: Prepayment Make-Whole Fee ($) and Total Senior Loan Payoff Wire ($) |
| `C41` | Live formula: Pre-Operational Net Seller Proceeds ($) |

---

## Deliverable 2: JSON Schema (`/workspace/output/pre_closing_settlement_schedule.json`)

Write valid UTF-8 JSON matching this exact structure (replace all `0`, `0.0`, `""`, and `[]` placeholders with your verified values; round dollar amounts to 2 decimal places and express `*_rate_decimal` fields as decimal fractions, e.g., `0.0500` for `5.00%`):

```json
{
  "deal_terms_and_allocation": {
    "seller_entity": "",
    "purchaser_entity": "",
    "escrow_title_company": "",
    "psa_effective_date": "YYYY-MM-DD",
    "accelerated_closing_date": "YYYY-MM-DD",
    "cutoff_date": "YYYY-MM-DD",
    "gross_purchase_price_usd": 0.0,
    "irc_1060_real_property_allocation_usd": 0.0,
    "irc_1060_ffe_personal_property_allocation_usd": 0.0,
    "tn_recordation_transfer_tax_usd": 0.0,
    "tn_recordation_transfer_tax_payer": "PURCHASER | SELLER",
    "earnest_money_posted_at_early_close_usd": 0.0,
    "additional_deposit_bypassed_usd": 0.0
  },
  "broker_fee_reconciliation": {
    "authoritative_broker_name": "",
    "authoritative_fee_rate_decimal": 0.0,
    "authoritative_fee_usd": 0.0,
    "internal_memo_fee_rate_decimal": 0.0,
    "internal_memo_fee_usd": 0.0,
    "broker_fee_variance_usd": 0.0
  },
  "property_tax_proration_2025": {
    "seller_proration_days": 0,
    "tax_year_days": 0,
    "county_re_annual_2024_usd": 0.0,
    "city_re_annual_2024_discounted_usd": 0.0,
    "city_re_annual_2024_gross_usd": 0.0,
    "county_pp_annual_2024_usd": 0.0,
    "city_pp_annual_2024_usd": 0.0,
    "prorated_county_re_seller_debit_usd": 0.0,
    "prorated_city_re_discounted_seller_debit_usd": 0.0,
    "prorated_city_re_gross_alternative_usd": 0.0,
    "prorated_county_pp_seller_debit_usd": 0.0,
    "prorated_city_pp_seller_debit_usd": 0.0,
    "total_seller_tax_proration_debit_discounted_city_usd": 0.0
  },
  "senior_debt_payoff_cadence": {
    "lender_name": "",
    "loan_number": "",
    "senior_loan_fixed_rate_decimal": 0.0,
    "principal_balance_usd": 0.0,
    "accrued_interest_to_2025_10_02_usd": 0.0,
    "quoted_payoff_as_of_2025_10_02_usd": 0.0,
    "actual_360_daily_per_diem_usd": 0.0,
    "extra_wire_cutoff_days": 0,
    "prepayment_makewhole_fee_usd": 0.0,
    "total_payoff_wire_for_2025_10_03_receipt_usd": 0.0
  },
  "settlement_summary_and_governance": {
    "pre_operational_net_seller_proceeds_usd": 0.0,
    "curative_and_conflict_flags": [],
    "escrow_release_recommendation": "AUTHORIZE_WITH_CURATIVE_ADJUSTMENTS | AUTHORIZE_PER_INTERNAL_CONTRACT_REQUEST_MEMO | HOLD_FOR_MAKEWHOLE_WAIVER"
  }
}
```

### Allowed `curative_and_conflict_flags` Codes

Include **only** the flag codes from the closed set below that are factually verified in the dataroom (order does not matter; omit inapplicable codes):

- `"BROKER_COMMISSION_RATE_CONFLICT"` — An internal deal summary specifies a different brokerage commission rate than the executed listing agreement and broker invoice.
- `"CORPORATE_CONSENT_UNDATED"` — Seller's authorizing corporate written consent leaves the effective calendar day blank for execution dating.
- `"ESCROW_AGENT_DESIGNATION_CONFLICT"` — An internal deal summary designates a different title/escrow company than the executed purchase and sale agreement.
- `"INTERNAL_MEMO_DATE_ANACHRONISM"` — An internal deal summary contains a year anachronism in its letter-of-intent date reference.
- `"LOAN_PREPAYMENT_MAKEWHOLE_APPLICABLE"` — Prepaying the senior loan on the scheduled closing date triggers a contractual prepayment make-whole fee.
- `"POST_INSPECTION_DEPOSIT_SUPERSEDED"` — Closing prior to expiration of the contractual inspection period supersedes funding of the post-inspection additional earnest money deposit.
- `"SELLER_RECORDATION_TAX_DEDUCTION"` — The purchase and sale agreement allocates state recordation/transfer taxes as a Seller deduction at closing.
- `"WIRE_CUTOFF_PER_DIEM_ADJUSTMENT"` — Wire receipt after the lender's same-day cutoff requires adding per-diem interest beyond the payoff quote's effective date.
