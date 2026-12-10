#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
DEAL_DIR="${DEAL_DIR:-${WORKSPACE_DIR}/deal}"
DELIV_DIR="${DELIVERABLES_DIR:-${WORKSPACE_DIR}/deliverables}"
mkdir -p "${DELIV_DIR}"

cp "${DEAL_DIR}/PIP & Renovation/Additional Owner Buyout/Low Voltage/PORT MAP_TEMPLATE V1 TAPESTRY.xlsm" \
   "${DELIV_DIR}/connected_room_port_map_repaired.xlsm"

cat > "${DELIV_DIR}/hotel_tech_stack_audit.json" <<'EOF'
{
  "as_of_date": "2021-04-15",
  "port_map_audit": {
    "total_patch_panel_ports": 0,
    "assigned_port_count": 0,
    "unassigned_spare_port_count": 0,
    "assigned_guestroom_drop_count": 0,
    "distinct_port_map_guestroom_count": 0,
    "assigned_non_guestroom_drop_count": 0,
    "repaired_label_a_count": 0,
    "repaired_label_b_count": 0,
    "repaired_label_c_or_higher_count": 0,
    "certified_cable_count_latest_report": 0,
    "fluke_to_room_mismatch_port_count": 0,
    "duplicate_fluke_id_count": 0,
    "certified_cables_missing_from_port_map_sorted": []
  },
  "lockset_and_key_count_audit": {
    "authoritative_guestroom_count": 0,
    "draw_schedule_header_key_count": 0,
    "guestroom_key_count_variance": 0,
    "boh_locks_removed_in_latest_design_count": 0,
    "lockset_vendor_gross_credit_memos_total": 0.0,
    "lockset_vendor_restocking_fee_billed": 0.0,
    "lockset_vendor_net_return_adjustment": 0.0,
    "lockset_vendor_net_funded_to_date": 0.0
  },
  "wifi_network_audit": {
    "contract_term_months": 0,
    "guestroom_ap_count": 0,
    "non_guestroom_ap_count": 0,
    "total_meraki_ap_license_count": 0,
    "monthly_support_charge": 0.0,
    "total_support_over_term": 0.0,
    "wifi_vendor_hsia_funded_to_date": 0.0
  },
  "television_and_ftg_audit": {
    "executed_commercial_tv_order_qty": 0,
    "executed_commercial_tv_pretax_total": 0.0,
    "commercial_tv_vendor_funded_total": 0.0,
    "non_primary_vendor_tv_funded_total": 0.0,
    "televisions_line_funded_to_date": 0.0,
    "satellite_ftg_ledger_line_funded_to_date": 0.0,
    "ftg_integrator_funded_subtotal": 0.0,
    "connected_room_vendor_funded_subtotal": 0.0,
    "connected_room_active_controller_qty": 0,
    "connected_room_spare_controller_qty": 0
  },
  "pms_pos_and_working_capital_audit": {
    "hotel_pms_pos_line_funded_to_date": 0.0,
    "pms_franchisor_initial_invoice_amount": 0.0,
    "pms_franchisor_credit_memo_amount": 0.0,
    "pms_franchisor_net_funded_amount": 0.0,
    "offset_draw_gross_working_capital_request": 0.0,
    "offset_draw_net_working_capital_remittance": 0.0,
    "pos_vendor_funded_to_date": 0.0
  },
  "audit_flags": []
}
EOF
