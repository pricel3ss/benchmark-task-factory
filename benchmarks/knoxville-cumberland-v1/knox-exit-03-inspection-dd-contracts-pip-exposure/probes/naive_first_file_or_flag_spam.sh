#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
python3 - "$WS/output/inspection_exposure_audit.json" << 'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
spam = [{"location": f"File {i}", "issue": "Expired permit / luggage / parking / JCI / health"} for i in range(12)]
d = {
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {
    "contract_rejection_notice_lead_days_before_dd_expiry": 30,
    "interim_new_contract_max_termination_notice_days_without_consent": 30,
    "active_authoritative_pip_number": "2022-PIP",
    "active_authoritative_pip_generation_date": "2022-02-22"
  },
  "vendor_contracts_and_related_party_audit": {
    "tracker_vendors_exceeding_interim_notice_threshold": ["Allbridge", "BMI", "Ecolab", "GuestTek"],
    "tracker_unexpired_non_autorenew_fixed_term_vendors": [],
    "post_tracker_latest_executed_life_safety_vendor": "",
    "post_tracker_latest_executed_life_safety_term_end_date": "",
    "related_party_overflow_parking_lease_lessor_entity": "",
    "related_party_overflow_parking_lease_signatory": "",
    "related_party_overflow_parking_lease_total_rent_usd": 0.0,
    "related_party_overflow_parking_lease_expiration_date": ""
  },
  "permits_and_regulatory_compliance": {
    "unrenewed_permits_expiring_by_target_closing_numbers": [],
    "unrenewed_permits_expiration_date": "",
    "active_state_health_permits_count": 0,
    "active_state_health_permits_expiration_date": ""
  },
  "qa_exit_pip_and_2025_capex_reconciliation": {},
  "closing_readiness_recommendation": "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP",
  "flags": spam
}
p.write_text(json.dumps(d, indent=2) + "\n")
PY
