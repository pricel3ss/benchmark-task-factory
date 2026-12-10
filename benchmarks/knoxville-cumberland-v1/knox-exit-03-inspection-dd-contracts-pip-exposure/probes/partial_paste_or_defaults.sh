#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cat << 'JSON' > "$WS/output/inspection_exposure_audit.json"
{
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {
    "contract_rejection_notice_lead_days_before_dd_expiry": 5,
    "interim_new_contract_max_termination_notice_days_without_consent": 30,
    "active_authoritative_pip_number": "PIP-010378",
    "active_authoritative_pip_generation_date": "2025-04-23"
  },
  "vendor_contracts_and_related_party_audit": {
    "tracker_vendors_exceeding_interim_notice_threshold": ["GuestTek", "MOOD Media", "Tritex", "Windstream"],
    "tracker_unexpired_non_autorenew_fixed_term_vendors": ["Tritex", "University of Tennessee"],
    "post_tracker_latest_executed_life_safety_vendor": "",
    "post_tracker_latest_executed_life_safety_term_end_date": "",
    "related_party_overflow_parking_lease_lessor_entity": "",
    "related_party_overflow_parking_lease_signatory": "",
    "related_party_overflow_parking_lease_total_rent_usd": 0.0,
    "related_party_overflow_parking_lease_expiration_date": ""
  },
  "permits_and_regulatory_compliance": {
    "unrenewed_permits_expiring_by_target_closing_numbers": ["14008745", "14008746", "14008744"],
    "unrenewed_permits_expiration_date": "2025-06-30",
    "active_state_health_permits_count": 0,
    "active_state_health_permits_expiration_date": "2025-06-30"
  },
  "qa_exit_pip_and_2025_capex_reconciliation": {
    "latest_qa_overall_score_pct": 90.48,
    "latest_qa_report_stay_score_pct": 85.5,
    "t12_stay_experience_dashboard_score_pct": 86.9,
    "exit_pip_total_facility_scope_items_count": 9,
    "precured_pip_scope_item_number": "",
    "precured_pip_qa_points_deducted": 0.0,
    "precured_pip_capex_approval_date": "",
    "precured_pip_capex_approved_amount_usd": 0.0,
    "remaining_uncured_exit_pip_facility_items_count": 9,
    "recorded_2025_capex_approvals_count": 41,
    "recorded_2025_capex_total_spend_usd": 318000.0,
    "largest_2025_single_capex_approval_usd": 51921.0,
    "second_largest_2025_single_capex_approval_usd": 40033.83,
    "frcm_last_cycled_renovation_year": 2020,
    "frcm_next_soft_goods_cycle_year": 2027
  },
  "closing_readiness_recommendation": "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP",
  "flags": []
}
JSON
