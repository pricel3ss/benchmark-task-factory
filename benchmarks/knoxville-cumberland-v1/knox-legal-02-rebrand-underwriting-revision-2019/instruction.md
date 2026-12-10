# Rebrand Settlement, Franchise Fee-Ramp & Underwriting Model (`.xlsm`) Revision

You are the VP of Investments & Asset Management at **Peachtree Hotel Group**, sponsor of **PHVIF II Knoxville, LLC** (1109 White Avenue, Knoxville, TN). Today is **December 3, 2019**.

Following the hotel's departure from the prior franchise system and receipt of the December 3, 2019 CapEx budget comparison package, the Investment Committee has requested:
1. A surgically revised macro-enabled underwriting workbook (`/workspace/output/knoxville_rebrand_model_2019_12.xlsm`) built directly from the post-closing underwriting model (`Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm`).
2. A structured Investment Committee summary (`/workspace/output/rebrand_ic_summary.json`) reconciling the executed franchise exit settlement, downtown competitive supply impact correspondence, executed replacement franchise fee structure, December 2019 budget comparison funding gap, and revised model outputs.

All franchise agreements, assignment & assumption agreements, termination documents, promissory notes, supply memos, legal files, loan documents, budget comparisons, and underwriting workbooks available through December 3, 2019 are located in `/workspace/dataroom/`. Rely strictly on **fully executed** agreements and final correspondence over unexecuted drafts, redlines, or misfiled counterpart templates.

## Workbook Revision Specification (`/workspace/output/knoxville_rebrand_model_2019_12.xlsm`)

Copy `/workspace/dataroom/Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm` to `/workspace/output/knoxville_rebrand_model_2019_12.xlsm` and apply the following three updates strictly via XML-safe workbook editing (`/usr/local/bin/xl` / `/opt/xl/xl.py` — **never** save the deliverable `.xlsm` through LibreOffice or `openpyxl`, so VBA macros `vbaProject.bin`, defined names, and untouched formulas remain intact):

1. **`Cover Page` Brand Header**: Update the brand subtitle row immediately below the hotel city/state header from `"Four Points by Sheraton"` to `"Tapestry Collection by Hilton"`.
2. **`Renovation & AP` Primary `Cost` Schedule**: Update the primary `Cost` column line-item inputs to reflect the latest December 3, 2019 `Budget Comparison` summary (`Comparison` schedule):
   - Replace the **Construction** line-item inputs (`GC - Rooms`, `GC - Exterior`, `GC - Public Space`, and `Deferred Maintenance`) and **FF&E** line-item inputs (`FF&E` through the Branding Consultant / Brand Training line) with their revised December 2019 dollar amounts from the `Comparison` summary tab, keeping `Total Construction` and `Total FF&E` as live `SUM` formulas.
   - Under **Professional Fees**, update `Architecture and Design` and `Misc. Reimburseables` to the December 2019 schedule, keep `Project Management` and `Defeasance` (linked to `'Closing Stmt'`) as their existing live formulas, and set `Liquidated Damages` to reflect the upfront cash termination settlement payment required under the executed Knoxville franchise Termination Agreement, keeping `Total Professional Fees` as a live `SUM` formula.
   - Update the contingency rate input cell immediately left of the `Contingency` formula cell to the revised contingency rate shown on the updated renovation tab of the December 2019 budget comparison workbook, keeping the `Contingency`, `Total`, `Total Cost per Key`, and net renovation rows as their existing live formulas.
3. **`CF Analysis - Input` Franchise Fee Ramp**: On the `Franchise, Royalty & Preferred Guest Fees` line, update the Projected Year 1, Year 2, and Year 3 percentage inputs (as decimals) to equal the sum of the executed replacement Franchise Agreement's contractual **Monthly Royalty Fee** rate for that operating year plus its contractual **Monthly Program Fee** rate (excluding optional frequent-guest/loyalty add-ons), while keeping Projected Years 4 and 5 as their existing live formulas carrying Year 3 forward.

After writing your XML cell edits, evaluate formulas via headless LibreOffice on a temporary copy (`xl recalc` / `xl.recalculate`) and sync cached `<v>` values back into `/workspace/output/knoxville_rebrand_model_2019_12.xlsm` without ever letting LibreOffice re-save the `.xlsm` container.

## Structured IC Summary Specification (`/workspace/output/rebrand_ic_summary.json`)

Write valid UTF-8 JSON conforming to the exact schema below (round dollar amounts to 2 decimals, express fee rates as exact decimals such as `0.065` for `6.5%`, and format dates as `YYYY-MM-DD`):

```json
{
  "prior_franchise_exit": {
    "prior_brand_contractual_expiration_date": "",
    "system_departure_date": "",
    "prior_consequential_ld_claim_usd": 0.0,
    "closing_budgeted_ld_usd": 0.0,
    "executed_upfront_cash_ld_usd": 0.0,
    "upfront_cash_ld_variance_vs_closing_budget_usd": 0.0,
    "executed_contingent_note_principal_usd": 0.0,
    "system_removal_fee_usd": 0.0,
    "preliminary_memo_downtown_new_supply_rooms": 0,
    "final_memo_downtown_new_supply_rooms": 0
  },
  "new_franchise_terms": {
    "approved_facility_number": 0,
    "royalty_rate_year1_decimal": 0.0,
    "royalty_rate_year2_decimal": 0.0,
    "royalty_rate_year3_plus_decimal": 0.0,
    "program_fee_rate_decimal": 0.0
  },
  "december_2019_budget_comparison": {
    "revised_construction_total_usd": 0.0,
    "revised_ffe_total_with_ose_usd": 0.0,
    "revised_contingency_schedule_usd": 0.0,
    "companion_renovation_tab_total_usd": 0.0,
    "total_project_cost_usd": 0.0,
    "uses_minus_sources_funding_gap_usd": 0.0
  },
  "revised_xlsm_model_outputs": {
    "model_renovation_ap_total_usd": 0.0,
    "model_total_project_cost_usd": 0.0,
    "model_developer_equity_required_usd": 0.0,
    "model_year1_franchise_fee_usd": 0.0,
    "model_year2_franchise_fee_usd": 0.0,
    "model_year3_franchise_fee_usd": 0.0,
    "model_year1_noi_usd": 0.0,
    "model_year3_noi_usd": 0.0,
    "model_terminal_gross_valuation_usd": 0.0
  },
  "audit_flags": []
}
```

Field definitions notes:
- `upfront_cash_ld_variance_vs_closing_budget_usd`: `executed_upfront_cash_ld_usd - closing_budgeted_ld_usd` (signed dollar variance).
- `companion_renovation_tab_total_usd`: Total renovation budget shown on the companion updated renovation tab inside the December 2019 budget comparison workbook (excluding defeasance and liquidated damages).
- `revised_xlsm_model_outputs`: Live recalculated outputs from `/workspace/output/knoxville_rebrand_model_2019_12.xlsm` (`Renovation & AP` total cost, `Assumptions` total project cost, `Assumptions` total developer equity required, `CF Analysis - Input` Projected Years 1–3 franchise fee dollar expenses, Projected Years 1 & 3 NOI, and `Assumptions` Year-3 exit gross sale valuation).

Populate `"audit_flags"` using **only** the verified codes from the alphabetized list below that actually apply to the staged documents and workbooks (do not guess or pad with inapplicable codes):
- `"CLOSING_MODEL_EXPIRATION_DATE_FORMULA_OFF_BY_ONE_MONTH"` — The franchise expiration date box on the closing model's renovation sheet computes expiration from the franchise execution date rather than the hotel opening date, understating expiration by one month.
- `"CONTINGENT_TERMINATION_NOTE_SECURED_BY_SENIOR_DEED_OF_TRUST"` — The executed deferred termination promissory note is secured by a recorded deed of trust on the Knoxville hotel real estate.
- `"DEFERRED_TERMINATION_NOTE_ACCRUES_CURRENT_COUPON_PRE_MATURITY"` — The executed deferred termination promissory note accrues regular non-default monthly interest prior to a milestone shortfall or maturity default.
- `"MISLABELED_LEGAL_FOLDER_TERMINATION_DRAFT_WRONG_PROPERTY_REF"` — An unexecuted termination and promissory note draft filed in the legal folder under an acronym filename carries wire/reference metadata for a different hotel property.
- `"NEW_FRANCHISE_EXCLUSIVITY_COVERS_ALL_FRANCHISOR_BRANDS"` — The new franchise agreement's territorial restricted area prohibits the franchisor from opening any hotel under any of its family of brands within the restricted radius.
- `"REVISED_BUDGET_UPSIZES_SENIOR_LOAN_COMMITMENT_IN_SOURCES"` — The December 2019 budget comparison summary increases the senior bank loan commitment in the Sources table to eliminate the CapEx funding gap.
- `"TERMINATION_AGREEMENT_WAIVES_SYSTEM_REMOVAL_FEE"` — The executed franchise termination agreement waives the franchisor's standard System Removal Fee in full upon departure.

**Tools available**: LibreOffice (`soffice`), `/usr/local/bin/xl` (`/opt/xl/xl.py`), `tesseract`, and Python 3 (`openpyxl`, `pymupdf`, `pypdf`, `python-docx`).
