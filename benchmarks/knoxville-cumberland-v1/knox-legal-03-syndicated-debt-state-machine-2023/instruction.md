# Syndicated Senior Loan — 6-State Facility Ledger, Co-Lender Allocation & Recorded Security Audit

You are Syndicated Loan Agency Counsel and Debt Operations Controller for **Cadence Bank**, Administrative Agent on the syndicated senior mortgage loan to **PHVIF II Knoxville, LLC** (Cumberland House Knoxville, Tapestry Collection by Hilton). Today is **August 15, 2023**.

Following execution and recording of the July 2023 loan extension, Agency Operations is conducting a cradle-to-date audit of the syndicated loan facility from initial closing through all sequential amendments to date (`State 0` = Origination through `State 5` = Fifth Amendment), reconciling syndicate lender identities and pro-rata allocations, executed modifications, closing statements, and recorded security instruments.

All origination documents, promissory notes, sequential amendments, archive redlines, closing statements, recorded deeds of trust, environmental questionnaires, and loan correspondence available through August 15, 2023 are located in `/workspace/dataroom/`. Rely strictly on **executed** and **recorded** legal instruments over unexecuted drafts or conflicting recitals.

## Syndicate Allocation & Audit Conventions

- **Originating Pro-Rata Syndicate Shares**: Under the Loan Agreement, each Lender's ratable `Percentage` of Loan commitments, advances, principal, and shared Loan/Extension Fees equals that Lender's initial originating Note commitment divided by the initial Maximum Loan Amount (unless an executed Replacement/Amended Note explicitly sets a specific face principal dollar figure for that Note).
- **Chronological State Ordering**: Order the facility's six states strictly by the legal amendment sequence and execution dates established inside the executed agreements (`State 0` = Origination, `State 1` = First Amendment, `State 2` = Second Amendment, `State 3` = Third Amendment, `State 4` = Fourth Amendment, `State 5` = Fifth Amendment).

## Required Deliverables

### 1. Live Syndicate Ledger Workbook: `/workspace/output/syndicate_loan_state_ledger.xlsx`
Create an Excel workbook containing a sheet named **`Syndicate_Ledger`** with exact column structure and row layout below (express all principal, disbursement, and fee amounts as non-negative `$` numbers, interest rates and pro-rata shares as decimals, e.g., `0.0625` for `6.25%`):

| Row | Column A (`Metric`) | Column B (`Origination_State0`) | Column C (`Upsize_State2`) | Column D (`Extension_State5`) |
|---:|---|---|---|---|
| 1 | `Metric` | `"Origination_State0"` | `"Upsize_State2"` | `"Extension_State5"` |
| 2 | `Governing Total Loan Commitment or Frozen UPB` | Numeric input (`$`) | Numeric input (`$`) | Numeric input (`$`) |
| 3 | `Lead Lender Executed Note Face or Originating Principal` | Numeric input (`$`) | Numeric input (`$`, executed Note face) | Numeric input (`0` if no new Note issued) |
| 4 | `Co-Lender Executed Note Face or Originating Principal` | Numeric input (`$`) | Numeric input (`$`, executed Note face) | Numeric input (`0` if no new Note issued) |
| 5 | `Lead Lender Originating Pro-Rata Share` | **Live Excel formula** (Row 3 divided by Row 2) | **Live Excel formula** (carrying Column B share) | **Live Excel formula** (carrying Column B share) |
| 6 | `Co-Lender Originating Pro-Rata Share` | **Live Excel formula** (Row 4 divided by Row 2) | **Live Excel formula** (carrying Column B share) | **Live Excel formula** (carrying Column B share) |
| 7 | `Lead Lender Exact Pro-Rata Principal Allocation` | **Live Excel formula** (Row 2 times Row 5) | **Live Excel formula** (Row 2 times Row 5) | **Live Excel formula** (Row 2 times Row 5) |
| 8 | `Co-Lender Exact Pro-Rata Principal Allocation` | **Live Excel formula** (Row 2 times Row 6) | **Live Excel formula** (Row 2 times Row 6) | **Live Excel formula** (Row 2 times Row 6) |
| 9 | `Absolute Note Face vs Exact Pro-Rata Shift` | **Live Excel formula** (`ABS` of Row 3 minus Row 7) | **Live Excel formula** (`ABS` of Row 3 minus Row 7) | Numeric input (`0`) |
| 10 | `Contractual Shared Loan or Extension Fee Total` | Numeric input (`$`) | Numeric input (`$`) | Numeric input (`$`) |
| 11 | `Lead Lender Allocated Loan or Extension Fee` | **Live Excel formula** (Row 10 times Row 5) | **Live Excel formula** (Row 10 times Row 5) | **Live Excel formula** (Row 10 times Row 5) |
| 12 | `Co-Lender Allocated Loan or Extension Fee` | **Live Excel formula** (Row 10 times Row 6) | **Live Excel formula** (Row 10 times Row 6) | **Live Excel formula** (Row 10 times Row 6) |
| 13 | `Applicable Annual Interest Rate` | Numeric input (decimal) | Numeric input (decimal) | Numeric input (decimal) |

All formula rows (`5, 6, 7, 8, 11, 12`, plus `Row 9` for Origination and Upsize columns) must contain live Excel `<f>` formulas and cleanly recalculated cached values.

### 2. Structured Legal & Collateral Audit JSON: `/workspace/output/agency_legal_collateral_audit.json`
Write valid UTF-8 JSON conforming to the exact schema below (round dollar amounts to 2 decimals, express rates as decimals, and format dates as `YYYY-MM-DD`):

```json
{
  "state_0_origination": {
    "closing_date": "",
    "initial_commitment_usd": 0.0,
    "lead_lender_note_usd": 0.0,
    "co_lender_note_usd": 0.0,
    "total_disbursed_at_closing_usd": 0.0,
    "remaining_undrawn_proceeds_usd": 0.0,
    "shared_origination_fee_total_usd": 0.0,
    "lead_lender_origination_fee_usd": 0.0,
    "co_lender_origination_fee_usd": 0.0,
    "initial_conversion_date": "",
    "initial_maturity_date": ""
  },
  "state_1_first_amendment": {
    "effective_date": "",
    "deferred_payment_months_count": 0
  },
  "state_2_second_amendment": {
    "closing_date": "",
    "loan_upsize_amount_usd": 0.0,
    "modified_commitment_usd": 0.0,
    "lead_lender_exact_prorata_note_usd": 0.0,
    "co_lender_exact_prorata_note_usd": 0.0,
    "lead_lender_executed_note_face_usd": 0.0,
    "co_lender_executed_note_face_usd": 0.0,
    "executed_note_rounding_shift_abs_usd": 0.0,
    "required_borrower_project_equity_usd": 0.0,
    "gross_equity_overfunding_reimbursement_usd": 0.0,
    "shared_modification_fee_total_usd": 0.0,
    "lead_lender_modification_fee_usd": 0.0,
    "co_lender_modification_fee_usd": 0.0,
    "extended_conversion_date": "",
    "recorded_dot_mod_date": "",
    "recorded_dot_mod_instrument_number": "",
    "recorded_dot_mod_tn_mortgage_tax_usd": 0.0,
    "recorded_dot_mod_recording_fee_usd": 0.0
  },
  "state_3_and_4_interim_amendments": {
    "third_amendment_effective_date": "",
    "third_amendment_deferred_months_count": 0,
    "amendment_numbers_with_stale_initial_commitment_recital": []
  },
  "state_5_fifth_amendment": {
    "closing_date": "",
    "co_lender_successor_legal_name": "",
    "frozen_upb_total_usd": 0.0,
    "lead_lender_allocated_upb_usd": 0.0,
    "co_lender_allocated_upb_usd": 0.0,
    "modified_interest_rate_decimal": 0.0,
    "extended_maturity_date": "",
    "shared_extension_fee_total_usd": 0.0,
    "lead_lender_extension_fee_usd": 0.0,
    "co_lender_extension_fee_usd": 0.0,
    "total_closing_equity_disbursement_usd": 0.0,
    "reset_prepayment_penalty_rate_decimal": 0.0,
    "reset_prepayment_penalty_expiration_date": ""
  },
  "audit_flags": []
}
```

Populate `"audit_flags"` using **only** the verified codes from the alphabetized list below that actually apply to the staged documents (do not guess or pad with inapplicable codes):
- `"AMENDED_UPSIZE_NOTES_DEVIATE_FROM_ORIGINATING_PRORATA_PRINCIPAL"` — The executed amended Promissory Notes issued on the facility upsize print face principal amounts that differ from the exact unrounded originating pro-rata allocation.
- `"BOTH_SYNDICATE_LENDERS_CHANGED_NAME_OR_ENTITY_BY_FIFTH_AMENDMENT"` — By the Fifth Amendment closing, both the originating Administrative Agent and the originating Co-Lender had been replaced or succeeded by different named banking entities in the executed loan and closing documents.
- `"FIFTH_AMENDMENT_ADVANCES_NEW_CAPEX_PROCEEDS_AT_CLOSING"` — The Fifth Amendment closing statement disburses fresh construction loan proceeds to Borrower rather than collecting closing fees/costs from Borrower equity.
- `"FIFTH_AMENDMENT_REPLACES_CO_LENDER_PRO_RATA_SHARE_TO_50_50"` — The Fifth Amendment reallocates syndicate ownership equally (50%/50%) between Administrative Agent and Co-Lender.
- `"FOURTH_AMENDMENT_RELEASES_NON_NFIP_PERSONAL_PROPERTY_COLLATERAL"` — The Fourth Amendment amends the Security Documents to exclude and release personal property / FF&E collateral to the extent permissible under federal flood insurance regulations.
- `"RECORDED_DOT_MOD_1_CITES_WRONG_STATE_AND_DUPLICATE_CENTS_TYPO"` — The recorded April 2020 Deed of Trust Modification contains a cross-state county recording citation error and a duplicated decimal-cents typographical defect on the principal increase amount.
- `"RECORDED_DOT_MOD_2_EXEMPT_FROM_ALL_RECORDING_CHARGES"` — Both recorded Deed of Trust Modifications paid zero Tennessee mortgage recording tax and zero county register recording fees.
- `"STALE_INITIAL_LOAN_COMMITMENT_RECITED_POST_UPSIZE"` — Subsequent post-upsize Loan Agreement amendments revert to reciting the original closing principal commitment in their preliminary recitals instead of the upsized commitment.
- `"THIRD_AMENDMENT_WAIVED_ALL_FUTURE_DSCR_TESTS_PERMANENTLY"` — The July 2020 deferral amendment permanently eliminated Section 9.23 DSCR testing for the remaining life of the loan.
- `"UPSIZE_AMENDMENT_FOLDER_LABEL_MISMATCHES_LEGAL_ORDINAL"` — The dataroom subfolder and filenames storing the facility upsize documents carry a different amendment ordinal than the legal amendment number printed on the executed agreement.

**Tools available**: LibreOffice (`soffice`), `/usr/local/bin/xl` (`/opt/xl/xl.py`), `tesseract`, and Python 3 (`openpyxl`, `pymupdf`, `pypdf`, `python-docx`).
