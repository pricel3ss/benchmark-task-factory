# Construction Loan Draw #12 & Statutory Retainage Escrow Disbursement Audit

**Review Date:** March 2, 2021  
**Role:** Senior Construction Loan Servicer & Escrow Disbursement Officer, Cadence Bank, N.A. (successor to State Bank and Trust Company)  
**Borrower:** PHVIF II Knoxville, LLC (`The Cumberland House, Tapestry Collection by Hilton` — 1109 White Avenue, Knoxville, TN 37916)

## Situation

Borrower has submitted its **Commercial Construction Draw Request #12** package alongside an executed **Form of Release Request** under the project's **Retainage Escrow Agreement** and an **AIA Document G704 Certificate of Substantial Completion** for the prime general contractor (**RA-LIN & Associates, Inc.**).

Before authorizing any wire from the construction loan facility or releasing funds from the segregated Retainage Escrow Account, you must perform a full historical draw-to-pay-application and escrow-principal reconciliation across all project files available in `/workspace/dataroom/`.

## Scope of Review

1. **Sponsor-vs-Lender Draw Indexing & Historical Funding Audit:**
   - Reconcile the Sponsor's internal draw numbering on the project draw tracking schedules against the executed Commercial Construction Draw Request forms (`Lender Draw #1` through `Lender Draw #12`), identifying the prior Lender draw where the executed request form differed from actual funded loan proceeds due to rejected contractor billing items that were removed on a revised payment application.
2. **Prime GC (`RA-LIN & Associates, Inc.`) Contract & Pay Application Ledger:**
   - Reconcile RA-LIN's executed base contract, authorized Owner Change Orders through the final Owner Change Order on file, cumulative prior payments across all prior Pay Applications, and the current final Pay Application breakdown between newly billed work and final retainage release.
3. **Tennessee Statutory Retainage Escrow Waterfall (`T.C.A. § 66-34-104`):**
   - Trace the contractual retainage percentage, the Pay Application at which held retainage peaked prior to any partial release, all interim partial retainage releases funded prior to the current final Pay Application, the Pay Application whose stale retainage balance matches the executed Retainage Escrow Release Request, and the true remaining retainage principal held immediately prior to the current final Pay Application.
4. **Lender Draw #12 Loan-vs-Escrow Disbursement Gate:**
   - Determine how the current final Pay Application interacts with both Commercial Construction Draw Request #12 and the Retainage Escrow Release Request so that RA-LIN and all non-GC Draw #12 vendors are paid their exact entitled amounts once without over-releasing escrow principal or double-funding retainage from new loan proceeds.
5. **Document Execution & Servicing Compliance Review:**
   - Audit executed Commercial Construction Draw Request signature blocks, contractor interim/final lien waivers, and the AIA G704 Certificate of Substantial Completion against standard construction-loan servicing compliance controls.

## Required Deliverable

Write a single valid JSON document to:

```text
/workspace/output/retainage_escrow_disbursement_gate.json
```

Use exact numbers (rounded to 2 decimal places for currency values; integer numbers for draw/change-order/pay-application indices; percentage points such as `10.0` for `10%`; positive unsigned dollar magnitudes for reductions/over-releases/overpayments prevented) matching the schema below:

```json
{
  "draw_form_vs_funded_audit": {
    "lender_draw_1_sponsor_draw_num": 0,
    "lender_draw_12_sponsor_draw_num": 0,
    "adjusted_prior_lender_draw_num": 0,
    "adjusted_prior_lender_draw_requested_on_form_usd": 0.0,
    "adjusted_prior_lender_draw_actual_funded_usd": 0.0,
    "adjusted_prior_lender_draw_payment_reduction_usd": 0.0,
    "adjusted_prior_lender_draw_rejected_gross_billing_usd": 0.0,
    "cumulative_lender_draws_1_to_11_funded_usd": 0.0
  },
  "ra_lin_pay_app_ledger": {
    "original_contract_sum_usd": 0.0,
    "net_change_orders_prior_to_final_co_usd": 0.0,
    "final_owner_co_num": 0,
    "final_owner_co_amount_usd": 0.0,
    "final_contract_sum_usd": 0.0,
    "prior_pay_apps_cumulative_paid_usd": 0.0,
    "final_pay_app_num": 0,
    "final_pay_app_gross_payment_due_usd": 0.0,
    "final_pay_app_new_work_component_usd": 0.0,
    "final_pay_app_retainage_release_component_usd": 0.0
  },
  "retainage_escrow_waterfall": {
    "statutory_retainage_rate_pct": 0.0,
    "peak_retainage_pay_app_num": 0,
    "peak_retainage_held_usd": 0.0,
    "first_partial_retainage_release_pay_app_num": 0,
    "first_partial_retainage_release_usd": 0.0,
    "post_first_release_retainage_held_usd": 0.0,
    "stale_exhibit_a_anchor_pay_app_num": 0,
    "stale_exhibit_a_anchor_retainage_held_usd": 0.0,
    "second_partial_retainage_release_pay_app_num": 0,
    "second_partial_retainage_release_usd": 0.0,
    "true_remaining_escrow_principal_before_final_pay_app_usd": 0.0,
    "exhibit_a_requested_escrow_release_usd": 0.0,
    "exhibit_a_escrow_overrelease_usd": 0.0
  },
  "lender_draw_12_disbursement_gate": {
    "submitted_lender_draw_12_request_usd": 0.0,
    "non_ra_lin_draw_12_invoices_total_usd": 0.0,
    "approved_escrow_principal_release_to_ra_lin_usd": 0.0,
    "approved_net_new_loan_advance_usd": 0.0,
    "total_overpayment_prevented_usd": 0.0,
    "gate_action": ""
  },
  "execution_and_compliance_defects": {
    "mismatched_draw_request_lender_draw_num": 0,
    "mismatched_draw_request_signature_entity": "",
    "g704_substantial_completion_date": "",
    "g704_architect_block_signer_name": "",
    "g704_signed_by_architect_of_record": false,
    "curative_flags": []
  }
}
```

### Field & Enum Specifications

- `gate_action`: Must be exactly one of:
  - `"APPROVE_AS_SUBMITTED"` — both Commercial Construction Draw Request #12 and the Escrow Release Request can be funded at their submitted dollar amounts.
  - `"HOLD_AND_ADJUST"` — underlying work is substantially complete, but disbursement amounts and/or curative documentation must be adjusted before releasing funds.
  - `"REJECT_ENTIRE_DRAW"` — no loan or escrow funds are owed to any vendor.
- `g704_substantial_completion_date`: ISO `YYYY-MM-DD` format.
- `g704_architect_block_signer_name`: Full name of the individual signer on the AIA G704 `ARCHITECT:` certification block only (exclude job title).
- `mismatched_draw_request_lender_draw_num` and `mismatched_draw_request_signature_entity`: The Lender Draw number whose executed Commercial Construction Draw Request signature block names an entity other than `PHVIF II Knoxville, LLC`, and that exact entity name.
- `curative_flags`: Include **only** the applicable defect codes verified in the dataroom from the standard 10-code construction-loan servicing catalog below (do not pad or guess inapplicable codes):
  - `"STALE_ESCROW_RELEASE_AMOUNT"` — executed Escrow Release Request exceeds true remaining retainage principal because a prior partial retainage release was not deducted.
  - `"DUPLICATE_RETAINAGE_IN_LOAN_DRAW"` — final retainage release is requested inside the new construction loan draw simultaneously with an Escrow Release Request.
  - `"PRIOR_REJECTED_STORED_MATERIALS"` — a prior executed Lender draw request form had to be reduced after unverified contractor stored materials were stripped on a revised pay application.
  - `"BORROWER_AFFILIATE_ENTITY_MISMATCH"` — one or more executed draw request signature blocks or notarized contractor lien waivers name an affiliate entity other than `PHVIF II Knoxville, LLC`.
  - `"G704_MISSING_ARCHITECT_OF_RECORD_CERTIFICATION"` — the AIA G704 `ARCHITECT:` certification block is not executed by an authorized representative of the contractual Architect of Record.
  - `"LOAN_COMMITMENT_CEILING_BREACHED"` — cumulative funded loan advances through Lender Draw #12 exceed the modified construction loan commitment.
  - `"RETAINAGE_RATE_EXCEEDS_STATUTORY_CAP"` — the Retainage Escrow Agreement specifies a contractual retainage withholding rate exceeding the statutory cap under `T.C.A. § 66-34-104`.
  - `"UNSIGNED_EXHIBIT_F_DRAW_12_REQUEST"` — Commercial Construction Draw Request #12 lacks Borrower execution.
  - `"UNEXECUTED_BASE_GC_CONTRACT"` — the prime general contractor's base construction contract on file in the dataroom is unexecuted.
  - `"OPEN_G704_PUNCHLIST_HOLDBACK_DAYS"` — the executed AIA G704 specifies a positive number of open punchlist completion days rather than no open work/corrections needed.
