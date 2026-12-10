# Post-Mod #4 Unencumbered-by-Brand Sale vs. Franchise Assumption Counterfactual & Payoff Friction Analysis

**Evaluation Date (`T0`):** January 15, 2023  
**Role:** Hospitality Investment Banking & Dispositions Director Advising Seller (`PHVIF II Knoxville, LLC`)  
**Property:** *The Cumberland House Knoxville, Tapestry Collection by Hilton* (1109 White Avenue, Knoxville, TN 37916)

## Situation

Following the January 2023 execution of the Fourth Amendment to its syndicated senior mortgage loan, Seller (`PHVIF II Knoxville, LLC`) has received two competing institutional Letters of Intent (`LOIs`) evaluated on an immediate **January 15, 2023** disposition cutover basis (`Disposition_Advisory/Competing_LOIs_and_Servicer_Statement_2023_01_13.xlsx`):

- **`OFFER_A_UNENCUMBERED`:** Requires Seller to terminate the Hilton Tapestry Collection Franchise Agreement effective as of closing and bear 100% of contractual franchise termination Liquidated Damages out of Seller closing proceeds.
- **`OFFER_B_HILTON_ASSUMPTION`:** Buyer assumes the Tapestry branding via a Change of Ownership Transfer (Transferee pays Hilton's standard Change of Ownership Application Fee directly to Hilton; Seller pays Hilton's standard Product Improvement Plan [`PIP`] preparation fee at closing, avoiding termination Liquidated Damages).

Seller's preliminary broker deck suggested that `OFFER_B_HILTON_ASSUMPTION` yields higher net equity proceeds based on a `36-month T-12` combined-fee heuristic, a preliminary senior bank prepayment penalty assumption, and potential closing-escrow payoff of the surviving 2019 Marriott Promissory Note. You must audit all executed franchise, disclosure, renovation, operating, and loan documents in `/workspace/dataroom/` as of **January 15, 2023** to quantify true exit friction and recommend the optimal bid.

## Scope of Dispositions & Exit-Friction Audit

1. **Operating Rooms Revenue & Broker Heuristic vs. Binding Contractual Liquidated Damages:**
   - Extract full-year Gross Rooms Revenue (`ROOMS REVENUE` summing the 12 monthly actual columns) from the FY2021 and FY2022 hotel operating statements (`Financials/`), and verify the hotel's post-renovation Tapestry operating tenure prior to `T0`.
   - First, quantify the preliminary broker `36 × T-12 (FY2022) combined Monthly Royalty + Monthly Program Fees` benchmark at both the Year-2 ramped combined rate and the full un-ramped combined rate, together with their positive anti-ramp spread.
   - Second, determine the **actual binding contractual Liquidated Damages** governed by the executed Hilton Tapestry Franchise Agreement as of `2023-01-15` (applying the contract's exact month multiplier, lookback window, fee base, and anti-ramp rule), and quantify the signed variance (`broker un-ramped 36x T-12 heuristic minus binding contractual Liquidated Damages`).
2. **Territorial Exclusivity Terms & Change of Ownership Fee Schedule:**
   - Audit the executed Franchise Agreement's Restricted Area Provision (radius in miles, whether it applies solely to the Tapestry brand or to all Hilton brands, exact expiration date, and calendar days remaining from `2023-01-15`) and extract Hilton's standard Change of Ownership Franchise Application Fee and PIP preparation fee from the Tapestry Franchise Disclosure Document (`FDD`).
3. **Senior Syndicated Mortgage Payoff, Fourth Amendment Collateral Status & 2019 Marriott Note Lien Review:**
   - Determine the applicable Prepayment Make-whole Fee percentage and dollar fee under the executed Senior Loan Agreement for a bona-fide third-party property sale on `2023-01-15`, compute exact senior loan accrued interest and total payoff at closing using the servicer statement and executed loan agreements, verify the effective date and personal-property / FF&E collateral treatment of the Fourth Amendment (`Mod #4`), and confirm whether the surviving 2019 Marriott Promissory Note imposes a property-level lien or due-on-sale payoff requirement at closing.
4. **Net Seller Equity Proceeds Comparison & Board Recommendation:**
   - Compute exact net Seller equity proceeds (after brokerage/closing costs, applicable franchise termination LDs or Seller-paid PIP fee, senior mortgage payoff, and any required property-lien payoffs) for `OFFER_A_UNENCUMBERED` vs. `OFFER_B_HILTON_ASSUMPTION`, their signed dollar spread (`Offer A minus Offer B`), and the optimal board recommendation.

## Required Deliverables

Produce **both** deliverables below:

1. `/workspace/deliverables/brand_exit_vs_assumption_analysis.json` — Machine-readable counterfactual analysis matching the exact JSON schema below.
2. `/workspace/deliverables/disposition_friction_memo.md` — Quantitative board memorandum containing these four Markdown section headings:
   - `## 1. Executive Summary & Optimal Bid Recommendation`
   - `## 2. Franchise Termination Liquidated Damages vs. Broker Heuristic Audit`
   - `## 3. Restricted Area Exclusivity Cliff & Change of Ownership Transfer Economics`
   - `## 4. Senior Loan Prepayment, Mod #4 Collateral State & Marriott Note Lien Analysis`

### JSON Schema (`/workspace/deliverables/brand_exit_vs_assumption_analysis.json`)

Round currency amounts to `2` decimal places; express percentages as percentage points (e.g. `6.5` for `6.5%`, `2.0` for `2.0%`); use ISO `YYYY-MM-DD` dates:

```json
{
  "revenue_and_hilton_ld_audit": {
    "fy2021_gross_rooms_revenue_usd": 0.0,
    "fy2022_gross_rooms_revenue_usd": 0.0,
    "trailing_24m_gross_rooms_revenue_usd": 0.0,
    "broker_36m_t12_ramped_combined_ld_usd": 0.0,
    "broker_36m_t12_unramped_combined_ld_usd": 0.0,
    "broker_36m_t12_ramp_spread_usd": 0.0,
    "contractual_hilton_ld_multiplier_months": 0,
    "contractual_unramped_royalty_rate_pct": 0.0,
    "contractual_avg_monthly_royalty_base_usd": 0.0,
    "contractual_hilton_termination_ld_usd": 0.0,
    "broker_unramped_vs_contractual_ld_variance_usd": 0.0
  },
  "territorial_and_transfer_terms": {
    "restricted_area_radius_miles": 0.0,
    "restricted_area_applies_solely_to_tapestry_brand": false,
    "restricted_area_expiration_date": "",
    "restricted_area_remaining_days_from_t0": 0,
    "transferee_change_of_ownership_application_fee_usd": 0.0,
    "seller_paid_hilton_pip_preparation_fee_usd": 0.0
  },
  "debt_collateral_and_payoff_audit": {
    "mod4_effective_date": "",
    "mod4_released_non_nfip_personal_property_ffe": false,
    "cadence_prepayment_makewhole_pct": 0.0,
    "cadence_prepayment_makewhole_fee_usd": 0.0,
    "senior_loan_accrued_interest_usd": 0.0,
    "senior_loan_total_payoff_at_closing_usd": 0.0,
    "marriott_note_property_lien_payoff_required_at_sale_usd": 0.0
  },
  "competing_bids_net_proceeds_and_decision": {
    "offer_a_net_seller_equity_proceeds_usd": 0.0,
    "offer_b_net_seller_equity_proceeds_usd": 0.0,
    "offer_a_minus_offer_b_net_proceeds_spread_usd": 0.0,
    "recommended_bid": "",
    "friction_audit_flags": []
  }
}
```

### Field & Enum Specifications

- `recommended_bid`: Must be either `"OFFER_A_UNENCUMBERED"` or `"OFFER_B_HILTON_ASSUMPTION"`.
- `friction_audit_flags`: Include **only** the verified legal/financial findings supported by `/workspace/dataroom/` from the alphabetized 8-code catalog below (do not pad or guess inapplicable codes):
  - `"CONTRACTUAL_LD_BELOW_BROKER_T12_HEURISTIC"` — binding franchise termination Liquidated Damages under the executed Hilton Franchise Agreement are materially lower than the preliminary broker `36 × T-12` combined-fee heuristic.
  - `"CONTRACTUAL_PER_KEY_MINIMUM_LD_TRIGGERED"` — as of `T0`, the hotel had operated under the Tapestry brand for fewer than two full years, triggering the franchise agreement's pre-second-anniversary per-guest-room minimum Liquidated Damages floor.
  - `"IMMINENT_RESTRICTED_AREA_EXPIRATION"` — the executed Franchise Agreement's brand-limited Restricted Area exclusivity expires within thirty calendar days after `T0`, eroding the territorial value of assuming the existing franchise.
  - `"MARRIOTT_NOTE_PROPERTY_LIEN_PAYOFF_REQUIRED"` — the surviving 2019 Marriott Promissory Note is secured by a recorded lien or due-on-sale clause encumbering `1109 White Avenue` that must be paid off out of property sale proceeds.
  - `"MARRIOTT_NOTE_UNSECURED_CORPORATE_OBLIGATION"` — the surviving 2019 Marriott Promissory Note is an unsecured corporate/guarantor obligation with zero mortgage lien or due-on-sale acceleration requirement upon a sale of `1109 White Avenue`.
  - `"NON_NFIP_PERSONAL_PROPERTY_COLLATERAL_RELEASED"` — the January 2023 Fourth Amendment (`Mod #4`) voided, released, and disclaimed senior lender security interests in personal property / FF&E not covered by NFIP flood insurance.
  - `"SENIOR_LOAN_PREPAYMENT_PENALTY_APPLICABLE"` — the executed Senior Loan Agreement imposes a non-zero Prepayment Make-whole Fee on a third-party property sale closing on `2023-01-15`.
  - `"SENIOR_LOAN_SALE_PREPAYMENT_FEE_WAIVED"` — the executed Senior Loan Agreement imposes zero Prepayment Make-whole Fee on a bona-fide third-party property sale closing on `2023-01-15`.
