# Syndicated Senior Loan — Covenant Surveillance & Cure Sizing Audit

You are the Portfolio Surveillance Officer at **Cadence Bank**, Administrative Agent for the syndicated mortgage loan to **PHVIF II Knoxville, LLC** (Cumberland House Knoxville, Tapestry Collection by Hilton). Today is **September 15, 2023**.

Following the July 2023 loan extension and receipt of August 2023 operating financials, the Credit Surveillance Committee has requested a formal covenant compliance audit covering two consecutive annual DSCR test dates under the Loan Agreement:
1. **August 31, 2022** (`Sep 1, 2021 – Aug 31, 2022` trailing 12 months) — retrospective audit quantifying the contractual covenant test outcome and any contractual principal cure paydown that was waived by amendment.
2. **August 31, 2023** (`Sep 1, 2022 – Aug 31, 2023` trailing 12 months) — live annual covenant test following the July 2023 loan modification and rate reset.

All loan documents, sequential amendments, closing statements, loan extension correspondence, hotel management agreements, relief notes, and operating income statements available through September 15, 2023 are located in `/workspace/dataroom/`.

## Surveillance Methodology & Bank Sizing Conventions

- **Contractual Annualized NOI**: Reconcile the borrower-supplied operating P&Ls in `/workspace/dataroom/` to strictly contractual **Annualized Net Operating Income** derived solely from the operation of the Premises under the Loan Agreement, reflecting the contractual Base Management Fee under the Hotel Management Agreement and contractual Property Reserve contributions required under the Loan Agreement.
- **Annualized Debt Service & Principal Cure Sizing**:
  - For pre-extension test dates prior to the July 2023 principal freeze, size contractual 12-month level-payment amortizing Principal & Interest off the modified maximum Loan commitment in effect on that test date over the full original post-Conversion amortization schedule (or, if sizing off back-solved Conversion Date principal, apply that same principal consistently to both Annualized Debt Service and the principal cure paydown).
  - For post-extension test dates after the July 2023 modification, size contractual 12-month level-payment Principal & Interest off the frozen Outstanding Loan Amount at the modified fixed interest rate using the amortization schedule documented in the July 2023 loan extension package.
  - Where contractual `DSCR` falls below the minimum covenant threshold, compute the exact principal paydown (`>= 0`) under the Loan Agreement's DSCR cure provision that reduces proportional amortizing debt service so that `Contractual NOI / Cured Annual Debt Service` equals the contractual minimum DSCR threshold.

## Required Deliverables

### 1. Live Surveillance Workbook: `/workspace/output/dscr_surveillance_schedule.xlsx`
Create an Excel workbook containing a sheet named **`Surveillance`** with exact column structure (`Column A` = Metric Label, `Column B` = `T12_Aug_2022`, `Column C` = `T12_Aug_2023`) and exact row layout (express all revenue, expense, reserve, debt-service, and cure paydown rows as non-negative dollar amounts where expenses/reserves/debt service are positive `$`):

| Row | Column A Label | Entry Type in Columns B & C |
|---:|---|---|
| 1 | `Metric` | Header strings: `B1 = "T12_Aug_2022"`, `C1 = "T12_Aug_2023"` |
| 2 | `Rooms Revenue` | Numeric input (`$` trailing-12-month Gross Rooms Revenue) |
| 3 | `Total Hotel Revenue` | Numeric input (`$` trailing-12-month Total Hotel Revenue) |
| 4 | `Gross Operating Profit` | Numeric input (`$` trailing-12-month Gross Operating Profit) |
| 5 | `Reported P&L Management Fee` | Numeric input (positive `$` management fee deducted on borrower P&Ls) |
| 6 | `Contractual Management Fee` | **Live Excel formula** (positive `$`) referencing Row 3 |
| 7 | `Operating Non-Op Expenses (Ex-Relief)` | Numeric input (positive `$` insurance, taxes, and leases excluding any non-operating debt-forgiveness/relief credits) |
| 8 | `Non-Operating Relief Credit Stripped` | Numeric input (positive `$` amount of any non-operating debt-forgiveness/relief credit removed from borrower P&Ls; `0` if none) |
| 9 | `Reported P&L FF&E Reserve` | Numeric input (positive `$` FF&E reserve deducted on borrower P&Ls) |
| 10 | `Contractual Property Reserve` | **Live Excel formula** (positive `$`) referencing Row 2 |
| 11 | `Reported P&L NOI` | Numeric input (`$` unadjusted trailing-12-month NOI reported on borrower P&Ls) |
| 12 | `Contractual Annualized NOI` | **Live Excel formula** reconciling Row 4 less Rows 6, 7, and 10 |
| 13 | `Applicable Loan Principal` | Numeric input (positive `$` applicable Loan commitment / frozen UPB on test date) |
| 14 | `Applicable Annual Interest Rate` | Numeric input (contractual fixed annual interest rate as decimal, e.g., `0.0725` for `7.25%`) |
| 15 | `Applicable Amortization Months` | Numeric input (applicable integer amortization term in months) |
| 16 | `Contractual Minimum DSCR Threshold` | Numeric input (minimum required DSCR ratio under the Loan Agreement) |
| 17 | `Annualized Debt Service` | **Live Excel formula** (positive `$`) computing 12 months of level-payment `PMT` from Rows 13, 14, and 15 |
| 18 | `Contractual DSCR` | **Live Excel formula** dividing Row 12 by Row 17 |
| 19 | `Contractual Cure Principal Paydown` | **Live Excel formula** computing the required principal cure paydown (`>= 0`) from Rows 12, 13, 16, and 17 |

All formula rows (`6, 10, 12, 17, 18, 19`) must contain live Excel `<f>` formulas and cleanly recalculated cached values.

### 2. Structured Surveillance Audit JSON: `/workspace/output/covenant_compliance_audit.json`
Write valid UTF-8 JSON conforming to the exact schema below (replace placeholder zeros/booleans/lists with verified values rounded to 2 decimals for dollar amounts, 4 decimals for DSCR ratios, and exact decimals for interest rates such as `0.0725` for `7.25%`):

```json
{
  "covenant_threshold_dscr": 0.0,
  "t12_aug2022": {
    "window": "2021-09 to 2022-08",
    "room_revenue": 0.0,
    "total_hotel_revenue": 0.0,
    "gop": 0.0,
    "mgmt_fee_reported": 0.0,
    "mgmt_fee_contractual": 0.0,
    "operating_nonop_expenses_ex_relief": 0.0,
    "nonop_relief_credit_stripped": 0.0,
    "ffe_reserve_reported": 0.0,
    "property_reserve_contractual": 0.0,
    "noi_reported_pnl": 0.0,
    "noi_contractual": 0.0,
    "applicable_principal": 0.0,
    "interest_rate": 0.0,
    "amortization_months": 0,
    "annual_debt_service": 0.0,
    "dscr_reported_pnl": 0.0,
    "dscr_contractual": 0.0,
    "covenant_passed": false,
    "cure_paydown_required_or_waived": 0.0,
    "waived_by_amendment_number": 0
  },
  "t12_aug2023": {
    "window": "2022-09 to 2023-08",
    "room_revenue": 0.0,
    "total_hotel_revenue": 0.0,
    "gop": 0.0,
    "mgmt_fee_reported": 0.0,
    "mgmt_fee_contractual": 0.0,
    "operating_nonop_expenses_ex_relief": 0.0,
    "nonop_relief_credit_stripped": 0.0,
    "ffe_reserve_reported": 0.0,
    "property_reserve_contractual": 0.0,
    "noi_reported_pnl": 0.0,
    "noi_contractual": 0.0,
    "frozen_upb": 0.0,
    "interest_rate": 0.0,
    "remaining_amortization_months": 0,
    "annual_debt_service": 0.0,
    "dscr_reported_pnl": 0.0,
    "dscr_contractual": 0.0,
    "covenant_passed": false,
    "cure_paydown_required": 0.0
  },
  "identified_anomalies": []
}
```

Populate `"identified_anomalies"` using **only** the verified codes from the alphabetized diagnostic list below that actually occur in the staged documents and P&Ls (do not guess or pad with inapplicable codes):
- `"AMENDMENT_WAIVED_BOTH_2022_AND_2023_DSCR"` — The pre-extension covenant waiver amendment waived both the August 31, 2022 and August 31, 2023 annual DSCR tests.
- `"DISTRIBUTIONS_PERMITTED_WHILE_DEFERRED_INTEREST_UNPAID"` — The COVID deferral amendments permit cash distributions to equity holders while capitalized Deferred Interest remains unpaid.
- `"EXTENSION_RESETS_FULL_AMORTIZATION_TERM"` — The July 2023 loan extension resets amortization to a fresh full original term rather than continuing the remaining months of the Conversion-Date schedule.
- `"MAKE_WHOLE_PENALTY_ON_SECTION_923_CURE"` — The Loan Agreement requires payment of a prepayment penalty or make-whole premium on a timely DSCR cure principal paydown.
- `"NONOP_DEBT_FORGIVENESS_CREDIT_IN_PNL"` — A non-operating debt-forgiveness or relief credit is embedded as a negative expense inside P&L Non-Operating Expenses during at least one audited T-12 window.
- `"OPERATING_KEY_COUNT_MISMATCH_VS_LOAN_DOCS"` — Available room-nights on the operating P&Ls imply a physical room count that differs from the room count recited in the loan modification documents.
- `"PNL_MGMT_FEE_BELOW_CONTRACTUAL_RATE"` — Borrower P&Ls deduct a restated management fee rate below the contractual Base Management Fee rate under the Management Agreement.
- `"PNL_RESERVE_ON_TOTAL_REV_VS_ROOM_REV"` — Borrower P&Ls calculate the FF&E/Property Reserve on Total Hotel Revenue rather than the revenue base required by the Loan Agreement.
- `"PNL_ROW_INDEX_SHIFT_ACROSS_YEARS"` — Line-item row indices below Non-Operating Expenses shift between the 2021/2022 and 2023 P&L workbooks due to a removed row.
- `"TWO_RELIEF_CREDITS_INSIDE_AUG2022_T12"` — Two separate monthly non-operating relief credits fall inside the September 2021 – August 2022 trailing-12-month test window.

**Tools available**: LibreOffice (`soffice`), `/usr/local/bin/xl` (`/opt/xl/xl.py`), and Python 3 (`openpyxl`, `pymupdf`, `pypdf`, `python-docx`).
