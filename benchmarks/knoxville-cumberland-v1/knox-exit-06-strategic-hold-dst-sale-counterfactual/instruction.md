# LPAC Strategic Alternatives & Related-Party DST Conflict Audit — Cumberland House Knoxville

**As-of Date:** August 14, 2025 (Formal Call-for-Offers Date)  
**Role:** Institutional Investment Counsel & Conflict-Review Advisor to the Limited Partner Advisory Committee (`LPAC`) of `Peachtree Hotel Venture Institutional Fund II` (`PHVIF II`)  
**Property:** Cumberland House Knoxville, Tapestry Collection by Hilton (`1109 White Avenue, Knoxville, TN`)

## Situation & Mandate

Today is **August 14, 2025**, the formal Call-for-Offers (`CFO`) deadline established in the exclusive listing broker's marketing campaign for `PHVIF II Knoxville, LLC`. Ahead of today's deadline, Sponsor executed a pre-emptive third-party Letter of Intent (`LOI`) following several rounds of redlined LOI exchanges.

Before the LPAC votes on whether to ratify the pre-emptive third-party disposition, direct Sponsor to execute an internal affiliate syndication into a Sponsor-managed Delaware Statutory Trust (`DST`) vehicle, or reject disposition offers and hold the property, examine `/workspace/dataroom/` and deliver:

1. **`/workspace/output/hold_dst_sale_comparison.xlsx`** — a live, formula-driven strategic alternatives workbook built from `/workspace/templates/hold_dst_sale_comparison_template.xlsx` (preserving the `Alternatives` tab layout, locked parameters in `C5:C6`, and Column `B`/`D` labels).
2. **`/workspace/output/strategic_alternatives_memo.json`** — a structured LPAC review and conflict-disclosure report matching the exact JSON schema below.

Do not modify any file inside `/workspace/dataroom/` or `/workspace/templates/`.

---

## Analytical & Governance Conventions

1. **Document Authority & Version Hierarchy:**
   - Establish governing brokerage, loan, marketing, operating, and DST terms from the most recent executed agreements, reports, and underwriting models as of **August 14, 2025** over superseded archive drafts.
   - For the operating valuation baseline, use the full-year **2025 Primary Forecast** (`Act-Fcst`) statement alongside the **most recent actual Trailing-12 (`T-12`)** P&L available in the dataroom as of August 14, 2025.
   - For the affiliate DST syndication counterfactual, use the **most recent** DST underwriting model in the dataroom (and separately record the transfer purchase price from any superseded earlier DST draft for LPAC version-control disclosure).

2. **Multi-Round LOI Negotiation Reconstruction:**
   - Inspect the LOI `.docx` redlines (including underlying Word revision markup where standard paragraph readers omit tracked deletions/insertions) alongside the final executed LOI PDF to reconstruct all **four** chronological negotiation rounds (`Round 1` Buyer initial offer, `Round 2` Seller redline counteroffer, `Round 3` Buyer revised counteroffer, and `Round 4` final agreed/executed pre-emptive LOI).

3. **Third-Party Net-of-Broker Proceeds vs. Affiliate DST Economics:**
   - Compute Fund II's pre-debt net-of-broker sale proceeds under the executed third-party LOI by deducting only the contractual third-party brokerage commission under the executed exclusive listing agreement.
   - Under the affiliate DST syndication counterfactual, no third-party listing brokerage commission is payable by Fund II (`$0` broker fee on the affiliate transfer purchase price paid to Fund II), while Sponsor and its affiliates earn four distinct DST fee/profit streams across the 10-year DST projection: (i) upfront DST acquisition fee, (ii) 10-year cumulative asset management fees (Years 1–10, excluding any terminal-year column beyond Year 10), (iii) 10-year cumulative master tenant profit splits (Years 1–10), and (iv) Year-10 subordinate disposition fee. Report all four fee streams as positive dollar amounts.
   - Define `fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd` (`Alternatives!C48`) as `Affiliate DST Transfer Purchase Price to Fund II - Third-Party Sale Net-of-Broker Proceeds to Fund II` (signed negative when the affiliate DST transfer yields less to Fund II than the third-party sale).

4. **Workbook Formula Integrity, Date Serials & Decimal Rates:**
   - Every cell designated `"Live formula"` in Column `D` of `hold_dst_sale_comparison_template.xlsx` (`C8`, `C23`, `C24`, `C30`, `C32`, `C33`, `C35`, `C36`, `C42`, `C47`, `C48`, `C49`, `C52`) must contain a live Excel formula rather than a hardcoded constant, and cached formula results must be recalculated (`xl recalc /workspace/output/hold_dst_sale_comparison.xlsx --write`; see `/workspace/tools/README.md`).
   - Enter workbook date cells (`C7`, `C51`, `C53`) as standard Excel 1900 date serial numbers (matching `C5 = 45883` for `2025-08-14`, i.e., days since `1899-12-30` or `DATE(YYYY,MM,DD)`).
   - Express all rate, yield, IRR, and load-fraction fields (`*_decimal`) as decimal fractions (e.g., `0.0500` for `5.00%`).

---

## Deliverable 1: Workbook Cell Map (`/workspace/output/hold_dst_sale_comparison.xlsx`)

Copy `/workspace/templates/hold_dst_sale_comparison_template.xlsx` to `/workspace/output/hold_dst_sale_comparison.xlsx` and complete sheet `Alternatives` (keep `C5:C6` and all Column `B`/`D` text intact):

| Cell(s) | Entry Rule |
|---|---|
| `C7`, `C8` | `C7` Excel date serial input (Executed LOI Date); `C8` live formula (Pre-Emptive Lead Days Before CFO = `C5 - C7`) |
| `C9`, `C10` | Numeric inputs: Active Confidentiality Agreements count and Completed Property Tours count from latest marketing update |
| `C12:C14` | Numeric inputs: Round 1 Initial Offer Price ($), Initial Earnest Money Deposit ($), and Due Diligence Period (days) |
| `C15:C16` | Numeric inputs: Round 2 Seller Counteroffer Price ($) and Initial Deposit ($) |
| `C17:C18` | Numeric inputs: Round 3 Buyer Revised Counteroffer Price ($) and Initial Deposit ($) |
| `C19:C22` | Numeric inputs: Round 4 Executed LOI Gross Purchase Price ($), Initial Deposit ($), Post-DD Additional Deposit ($), and Due Diligence Period (days) |
| `C23`, `C24` | Live formulas: Executed LOI Gross Price Gain Over Round 1 ($) and Gross Purchase Price Per Key ($) |
| `C26:C29` | Numeric inputs: FY 2025 Primary Forecast Total Hotel Revenue ($), GOP ($), EBITDA ($), and FF&E Replacement Reserve ($) |
| `C30` | Live formula: FY 2025 Primary Forecast Net Operating Income ($) |
| `C31` | Numeric input: Latest In-Period Trailing-12 Actual Net Operating Income ($) |
| `C32`, `C33` | Live formulas: Implied Pre-Emptive Sale Cap Rates on FY 2025 Forecast NOI and Latest In-Period T-12 NOI (decimal fractions) |
| `C34` | Numeric input: Contractual Third-Party Brokerage Commission Rate (decimal fraction) |
| `C35`, `C36` | Live formulas: Third-Party Sale Brokerage Commission ($) and Net-of-Broker Proceeds to Fund II ($) |
| `C38:C41` | Numeric inputs: Latest DST Transfer Purchase Price to Fund II ($), Interim Carry Costs ($), Upfront Selling/Syndication Load ($), and Total Investor Equity Raised ($) |
| `C42` | Live formula: Implied DST Upfront Mark-Up / Load Fraction of Equity Raised (`(Equity Raised - Transfer Purchase Price) / Equity Raised`, decimal fraction) |
| `C43:C46` | Numeric inputs (positive $): Sponsor Upfront DST Acquisition Fee, 10-Year Cumulative Asset Management Fees, 10-Year Cumulative Master Tenant Profit Splits, and Year-10 Subordinate Disposition Fee |
| `C47` | Live formula: Total Sponsor & Affiliate 10-Year DST Fee Capture ($) |
| `C48`, `C49` | Live formulas: Fund II LP Net-of-Broker Proceeds Delta (`DST Transfer Price - Third-Party Net-of-Broker Proceeds`, $) and Delta Per Key ($) |
| `C51`, `C52`, `C53` | `C51` date serial input (Extended Senior Loan Maturity Date); `C52` live formula (Remaining Calendar Days to Maturity from `C5`); `C53` date serial input (Senior Loan 1.0% Prepayment Make-Whole Expiration Date) |

---

## Deliverable 2: JSON Schema (`/workspace/output/strategic_alternatives_memo.json`)

Write valid UTF-8 JSON matching this exact structure (replace `0`, `0.0`, `""`, and `[]` placeholders with your verified values; round dollar amounts to 2 decimal places and express `*_decimal` fields as decimal fractions, e.g., `0.0500` for `5.00%`):

```json
{
  "as_of_cfo_date": "2025-08-14",
  "marketing_process_snapshot": {
    "executed_loi_date": "YYYY-MM-DD",
    "preemptive_lead_days_before_cfo": 0,
    "active_confidentiality_agreements_count": 0,
    "completed_property_tours_count": 0
  },
  "loi_negotiation_trajectory": {
    "round_1_initial_offer_price_usd": 0.0,
    "round_1_initial_deposit_usd": 0.0,
    "round_1_due_diligence_days": 0,
    "round_2_seller_counter_price_usd": 0.0,
    "round_2_seller_counter_deposit_usd": 0.0,
    "round_3_buyer_counter_price_usd": 0.0,
    "round_3_buyer_counter_deposit_usd": 0.0,
    "round_4_executed_price_usd": 0.0,
    "round_4_executed_initial_deposit_usd": 0.0,
    "round_4_post_dd_additional_deposit_usd": 0.0,
    "round_4_due_diligence_days": 0,
    "executed_price_gain_over_round_1_usd": 0.0,
    "executed_price_per_key_usd": 0.0
  },
  "preemptive_sale_valuation_and_proceeds": {
    "fy2025_forecast_total_revenue_usd": 0.0,
    "fy2025_forecast_gop_usd": 0.0,
    "fy2025_forecast_ebitda_usd": 0.0,
    "fy2025_forecast_ffe_reserve_usd": 0.0,
    "fy2025_forecast_noi_usd": 0.0,
    "latest_in_period_t12_noi_usd": 0.0,
    "implied_cap_rate_on_fy2025_forecast_noi_decimal": 0.0,
    "implied_cap_rate_on_latest_t12_noi_decimal": 0.0,
    "third_party_broker_fee_rate_decimal": 0.0,
    "third_party_sale_net_of_broker_proceeds_usd": 0.0
  },
  "affiliate_dst_counterfactual_and_conflict": {
    "superseded_archive_dst_transfer_price_usd": 0.0,
    "latest_dst_transfer_price_to_fund_ii_usd": 0.0,
    "latest_dst_interim_carry_costs_usd": 0.0,
    "latest_dst_upfront_selling_syndication_load_usd": 0.0,
    "latest_dst_total_investor_equity_raised_usd": 0.0,
    "implied_dst_upfront_load_fraction_decimal": 0.0,
    "projected_dst_year1_cash_on_cash_yield_decimal": 0.0,
    "projected_dst_10yr_investor_irr_decimal": 0.0,
    "sponsor_dst_acquisition_fee_usd": 0.0,
    "sponsor_10yr_asset_management_fees_usd": 0.0,
    "affiliate_10yr_master_tenant_profit_splits_usd": 0.0,
    "sponsor_year10_disposition_fee_usd": 0.0,
    "total_sponsor_and_affiliate_dst_fee_capture_usd": 0.0,
    "fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd": 0.0,
    "fund_ii_lp_net_proceeds_delta_per_key_usd": 0.0
  },
  "hold_debt_maturity_and_prepayment": {
    "extended_senior_loan_maturity_date": "YYYY-MM-DD",
    "remaining_calendar_days_to_maturity": 0,
    "makewhole_1pct_window_end_date": "YYYY-MM-DD",
    "zero_prepayment_fee_start_date": "YYYY-MM-DD"
  },
  "governance_and_conflict_flags": [],
  "lpac_strategic_recommendation": "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI | DIRECT_AFFILIATE_DST_SYNDICATION | REJECT_OFFERS_AND_HOLD_THROUGH_MATURITY"
}
```

### `lpac_strategic_recommendation` Decision Rule

Choose exactly one:
- `"APPROVE_PREEMPTIVE_THIRD_PARTY_LOI"` — Third-party net-of-broker proceeds to Fund II exceed the affiliate DST transfer purchase price, and the senior loan matures within 12 months of the Call-for-Offers date.
- `"DIRECT_AFFILIATE_DST_SYNDICATION"` — The affiliate DST transfer purchase price to Fund II is greater than or equal to third-party net-of-broker proceeds.
- `"REJECT_OFFERS_AND_HOLD_THROUGH_MATURITY"` — Neither condition above applies.

### Allowed `governance_and_conflict_flags` Codes

Include **only** the flag codes from the closed alphabetical taxonomy below that are factually verified in `/workspace/dataroom/` (order does not matter; omit inapplicable codes):

- `"AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT"` — Transferring the asset to the Sponsor-affiliated DST yields lower net-of-broker proceeds to Fund II LPs than the executed third-party LOI while generating multi-million-dollar upfront, ongoing, and disposition fees for Sponsor and its affiliates.
- `"BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW"` — The executed LOI grants Buyer an optional early-closing window commencing after the date on which the senior loan's contractual prepayment make-whole fee steps down to zero (in addition to the loan's bona-fide third-party sale waiver).
- `"DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT"` — The dataroom contains an earlier DST underwriting workbook at a lower transfer price and equity raise that is superseded by a later-dated DST underwriting model.
- `"EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT"` — The final executed LOI retains Buyer's initial contingency making earnest money deposits refundable if Hilton declines to grant a 15-year new franchise term.
- `"LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY"` — Word revision markup (`<w:del>` / `<w:ins>`) across the LOI files documents a four-step price and deposit negotiation from Buyer's initial offer through Seller's counteroffer and Buyer's interim counter to the executed pre-emptive price.
- `"NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE"` — Holding the property exposes Fund II to a senior loan maturity less than 12 months from the Call-for-Offers date alongside an approaching Fixed Renovation Cycle Management (`FRCM`) soft-goods renovation cycle.
- `"PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE"` — Closing the third-party sale under the executed LOI triggers a mandatory 1.0% senior loan prepayment make-whole fee payable by Borrower at closing.
- `"THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER"` — The final executed LOI purchase price exceeds Seller's initial July 25 redline counteroffer price.
