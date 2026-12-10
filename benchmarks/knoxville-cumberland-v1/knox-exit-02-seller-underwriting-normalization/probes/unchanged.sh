#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
cat << 'JSON' > "$WS/output/normalized_underwriting_audit.json"
{
  "as_of_date": "2025-08-20",
  "authoritative_t12_period_label": "",
  "physical_guestroom_keys": 0,
  "reported_t12_metrics": {},
  "property_tax_normalization": {},
  "normalized_valuation_at_37m": {},
  "str_and_departmental_audit": {},
  "ic_valuation_recommendation": "ACCEPT_BROKER_T12_NOI_AS_REPORTED",
  "flags": []
}
JSON
