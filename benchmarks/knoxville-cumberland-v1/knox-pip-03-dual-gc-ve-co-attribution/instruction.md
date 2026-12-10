# Dual-GC Consolidation, Value-Engineering Realization & Change-Order Attribution Audit

## Engagement Brief

**Effective Audit Date:** March 15, 2021  
**Client:** PHVIF II Knoxville, LLC (Sponsor Asset Management)  
**Property:** The Cumberland House Knoxville, Tapestry Collection by Hilton (1109 White Avenue, Knoxville, TN)  
**Role:** Owner's Construction Claims & Cost-Recovery Auditor

Following substantial completion of the Tapestry Collection brand conversion, sponsor asset management has engaged you to perform a forensic cost-attribution, fee-spread, and value-engineering (VE) realization audit across the project's general construction contracts.

During pre-construction and execution, ownership split the building envelope and interior renovation across an exterior prime general contractor and a separate interior general contractor, subsequently consolidated the interior contract and approved interior change orders beneath the prime exterior contract for lender draw administration, negotiated exterior and interior VE deducts, and later funded a separate post-closeout direct invoice from the interior contractor outside the consolidated prime contract. Using the dataroom staged under `/workspace/deal/`, prepare the audited JSON deliverable at:

```
/workspace/deliverables/dual_gc_co_attribution_audit.json
```

---

## Accounting & Attribution Rules

1. **Sign & Rounding Conventions:** Report all **credits, deducts, and net savings** (accepted or rejected VE deduct totals, VE scope-deletion credits, executed VE credit COs, and net realized VE impacts where credits exceed add-backs) as **negative** numbers. Report all **contract sums, positive budget variances, fee spreads, CO/PCO cost additions, lender adjustments that reduce a gross VE credit, VE clawbacks, and tracker overstatements** as **positive** numbers. Round monetary amounts to **2 decimal places** (`float`) and counts/identifiers to integers (`int`).
2. **Pre-Loan-Modification Construction Budget Progression:** Reconcile the **Total Construction** subtotal (construction hard-cost lines plus deferred maintenance, excluding FF&E, soft costs, and contingency) from the acquisition-closing column to the updated column in the lender budget comparison workbook (`pre_mod_construction_variance = pre_mod_updated_construction_budget - acquisition_closing_construction_budget`), and report the approved renovation budget tracker's `Total Construction` approved budget alongside its interim accepted exterior VE net credit figure.
3. **Exterior Prime Contract & Exterior VE:** From the prime exterior contractor's executed lump-sum agreement and attached Exhibits, extract the original proposal price, the total **Accepted** VE credit deducts, the total **Rejected** VE alternate deducts, and the resulting executed base contract price.
4. **Interior Consolidation, SOV Fee Spread & Post-Closeout Direct Billing:**
   - Compare the consolidated interior contract sum added to the prime contract via Potential Change Order (PCO) against the sum of all populated top-level division and alternate totals on the interior contractor's Pay Application #1 Schedule of Values breakdown (`pay_app1_sov_divisions_sum`, excluding indented sub-breakdowns beneath a division line so no trade is double-counted). Report `embedded_consolidation_fee_amount = consolidated_interior_contract_amount - pay_app1_sov_divisions_sum`.
   - From the final interior Change Order log rolled into the prime contractor's final interior rollup PCO, report the exact count of **approved** interior change orders (`approved_co_count_in_prime_rollup`, excluding declined items) and their dollar total (`approved_co_rollup_amount`).
   - From the interior contractor's post-closeout direct invoice funded outside the consolidated prime contract, report the billed invoice total (`post_closeout_direct_invoice_total`) and the line-item surcharge billed on that invoice for extra prime-contractor change-order charges (`post_closeout_prime_co_surcharge_amount`).
5. **Prime PCO Ledger & Procore Reason Attribution:**
   - Reconcile all numbered prime contractor Procore PCOs in the exterior contract change-order folder (including any early PCO documented inside an executed Owner Change Order package), using the **Revised** PCO wherever a revised version supersedes an earlier PCO and excluding any **VOIDED** PCO from `executed_prime_pco_count` (report voided PCOs in `voided_prime_pco_count`).
   - Isolate all **non-interior** executed prime PCOs (all executed prime PCOs excluding the two PCOs that consolidated the interior base contract and the final interior CO rollup). Report their net sum (`non_interior_prime_pco_net_total`) and attribute them across the four Procore `CHANGE REASON` categories printed on the PCOs (`Owner Request`, `Unforeseen Condition`, `Existing Condition`, and `Design Change`, treating Owner-directed scope items on an Owner Change Order without a different stated Procore reason as `Owner Request`).
   - Report `final_prime_consolidated_contract_sum` (executed prime base contract plus all executed prime PCOs) and `total_combined_gc_spend` (`final_prime_consolidated_contract_sum + post_closeout_direct_invoice_total`).
6. **VE Backfire, Tracker Discrepancy & Log Reconciliation Bridges:**
   - **Window VE Backfire & Tracker Discrepancy Bridge:** Quantify the exterior VE credit taken for deleting replacement of existing non-storefront window glass/glazing (`exterior_window_ve_delete_credit`, negative), the subsequent interior window replacement CO number (`interior_window_replacement_co_num`) and amount on the final interior CO log (`interior_window_replacement_co_log_amount`) versus the amount recorded for that same CO on the latest staged Owner budget tracker in `Estimates/Archive/` (`latest_owner_tracker_window_co_amount`), the resulting positive Owner tracker overstatement (`owner_tracker_window_co_overstatement = latest_owner_tracker_window_co_amount - interior_window_replacement_co_log_amount`), the follow-on interior window-sill replacement CO amount (`interior_window_sills_co_amount`), the exterior window-louver painting PCO amount (`exterior_window_louvers_pco_amount`), the sum of those three window-related add-back changes (`total_window_addback_changes`, using the CO log figure), and `net_realized_window_ve_impact = exterior_window_ve_delete_credit + total_window_addback_changes` (negative).
   - **Interior VE & Clawback Bridge:** From the official interior VE breakdown workbook, report the gross VE schedule credit (`interior_ve_schedule_gross_credit`, negative) and the positive lender adjustment reducing that credit (`lender_ve_credit_reduction`, positive), then trace the executed interior VE credit CO on the interior CO log (`executed_interior_ve_co_credit`, negative), the positive post-closeout direct-invoice line item clawing back a payment-schedule VE concession (`post_closeout_ve_concession_clawback`, positive), and `net_realized_interior_ve_credit = executed_interior_ve_co_credit + post_closeout_ve_concession_clawback` (negative).
   - **Field Incidents & Penultimate-to-Final Interior CO Log Bridge:** Quantify (a) the combined cost of the exterior structural slab cable strike/repair PCO and the resulting interior slab scanning CO (`slab_cable_strike_and_scanning_total`), (b) the exterior column EIFS texture remediation PCO required to conceal bleed-through noted in the project status reports (`exterior_column_eifs_remediation_pco_amount`), and (c) the exact reconciliation between the penultimate staged interior CO log summary subtotal (`penultimate_interior_co_log_subtotal`) and the final interior CO log rollup (`approved_co_rollup_amount`), identifying the single existing approved CO whose dollar amount changed between those two logs (`modified_existing_co_num` and `modified_existing_co_delta`) and the single newly added approved CO (`newly_added_co_num` and `newly_added_co_amount`).
7. **Material Audit Flags (Strict Cap — Maximum 6 Flags):**
   - Populate `audit_flags` with **only verified material findings** using canonical `code` values from the alphabetized audit taxonomy below (**maximum 6 entries**; submitting more than 6 entries or including unsubstantiated codes forfeits credit on `audit_flags`):
     - `DUPLICATE_RETAINAGE_BILLING` (`dollar_impact` = positive duplicate retainage amount billed across consolidated prime and interior payment applications)
     - `EXPIRED_INSURANCE_SURCHARGE` (`dollar_impact` = positive insurance lapse surcharge or back-charge assessed against the interior contractor)
     - `OWNER_TRACKER_CO_TRANSPOSITION` (`dollar_impact` = positive Owner tracker overstatement on the window replacement change order relative to the interior CO log)
     - `PAYMENT_SCHEDULE_VE_CLAWBACK` (`dollar_impact` = positive post-closeout direct-invoice clawback of a previously credited payment-schedule VE concession)
     - `PRIME_GC_CONSOLIDATION_FEE_SPREAD` (`dollar_impact` = positive embedded consolidation fee spread between the prime consolidation PCO and the interior Pay App #1 SOV sum)
     - `PRIME_GC_CO_SURCHARGE_PASS_THROUGH` (`dollar_impact` = positive post-closeout extra prime-contractor CO surcharge billed on the direct invoice)
     - `STRUCTURAL_SLAB_STRIKE_AND_SCANNING` (`dollar_impact` = positive combined exterior slab cable repair PCO and interior slab scanning CO cost)
     - `TAX_EXEMPT_SALES_TAX_OVERCHARGE` (`dollar_impact` = positive sales tax erroneously billed on tax-exempt owner-furnished material allowances)
     - `UNAUTHORIZED_ALLOWANCE_OVERRUN` (`dollar_impact` = positive unapproved allowance expenditure billed above contractual allowance caps without a change order)
     - `WINDOW_VE_SCOPE_BACKFIRE` (`dollar_impact` = positive total window add-back changes across interior windows, window sills, and exterior window louvers)

---

## Required JSON Output Schema

```json
{
  "as_of_date": "2021-03-15",
  "pre_loan_mod_construction_progression": {
    "acquisition_closing_construction_budget": 0.0,
    "pre_mod_updated_construction_budget": 0.0,
    "pre_mod_construction_variance": 0.0,
    "approved_pip_construction_budget": 0.0,
    "approved_budget_interim_exterior_ve_credit": 0.0
  },
  "exterior_prime_contract_and_ve": {
    "original_proposal_amount": 0.0,
    "accepted_ve_credit_total": 0.0,
    "rejected_ve_alternates_total": 0.0,
    "executed_base_contract_amount": 0.0
  },
  "interior_consolidation_and_fees": {
    "consolidated_interior_contract_amount": 0.0,
    "pay_app1_sov_divisions_sum": 0.0,
    "embedded_consolidation_fee_amount": 0.0,
    "approved_co_count_in_prime_rollup": 0,
    "approved_co_rollup_amount": 0.0,
    "post_closeout_direct_invoice_total": 0.0,
    "post_closeout_prime_co_surcharge_amount": 0.0
  },
  "prime_pco_and_total_gc_reconciliation": {
    "executed_prime_pco_count": 0,
    "voided_prime_pco_count": 0,
    "non_interior_prime_pco_net_total": 0.0,
    "non_interior_pco_by_procore_reason": {
      "Owner Request": {
        "pco_count": 0,
        "net_amount": 0.0
      },
      "Unforeseen Condition": {
        "pco_count": 0,
        "net_amount": 0.0
      },
      "Existing Condition": {
        "pco_count": 0,
        "net_amount": 0.0
      },
      "Design Change": {
        "pco_count": 0,
        "net_amount": 0.0
      }
    },
    "final_prime_consolidated_contract_sum": 0.0,
    "total_combined_gc_spend": 0.0
  },
  "ve_backfire_and_discrepancy_bridges": {
    "window_ve_backfire_bridge": {
      "exterior_window_ve_delete_credit": 0.0,
      "interior_window_replacement_co_num": 0,
      "interior_window_replacement_co_log_amount": 0.0,
      "latest_owner_tracker_window_co_amount": 0.0,
      "owner_tracker_window_co_overstatement": 0.0,
      "interior_window_sills_co_amount": 0.0,
      "exterior_window_louvers_pco_amount": 0.0,
      "total_window_addback_changes": 0.0,
      "net_realized_window_ve_impact": 0.0
    },
    "interior_ve_and_clawback_bridge": {
      "interior_ve_schedule_gross_credit": 0.0,
      "lender_ve_credit_reduction": 0.0,
      "executed_interior_ve_co_credit": 0.0,
      "post_closeout_ve_concession_clawback": 0.0,
      "net_realized_interior_ve_credit": 0.0
    },
    "field_incidents_and_co_log_reconciliation": {
      "slab_cable_strike_and_scanning_total": 0.0,
      "exterior_column_eifs_remediation_pco_amount": 0.0,
      "penultimate_interior_co_log_subtotal": 0.0,
      "modified_existing_co_num": 0,
      "modified_existing_co_delta": 0.0,
      "newly_added_co_num": 0,
      "newly_added_co_amount": 0.0
    }
  },
  "audit_flags": [
    {
      "code": "",
      "dollar_impact": 0.0,
      "primary_source": ""
    }
  ]
}
```
