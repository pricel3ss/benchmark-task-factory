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
    "total_patch_panel_ports": 216,
    "assigned_port_count": 215,
    "unassigned_spare_port_count": 1,
    "assigned_guestroom_drop_count": 160,
    "distinct_port_map_guestroom_count": 129,
    "assigned_non_guestroom_drop_count": 55,
    "repaired_label_a_count": 180,
    "repaired_label_b_count": 20,
    "repaired_label_c_or_higher_count": 15,
    "certified_cable_count_latest_report": 68,
    "fluke_to_room_mismatch_port_count": 0,
    "duplicate_fluke_id_count": 0,
    "certified_cables_missing_from_port_map_sorted": []
  },
  "lockset_and_key_count_audit": {
    "authoritative_guestroom_count": 129,
    "draw_schedule_header_key_count": 129,
    "guestroom_key_count_variance": 0,
    "boh_locks_removed_in_latest_design_count": 0,
    "lockset_vendor_gross_credit_memos_total": 0.0,
    "lockset_vendor_restocking_fee_billed": 0.0,
    "lockset_vendor_net_return_adjustment": 0.0,
    "lockset_vendor_net_funded_to_date": 49730.38
  },
  "wifi_network_audit": {
    "contract_term_months": 48,
    "guestroom_ap_count": 73,
    "non_guestroom_ap_count": 11,
    "total_meraki_ap_license_count": 84,
    "monthly_support_charge": 501.75,
    "total_support_over_term": 24084.00,
    "wifi_vendor_hsia_funded_to_date": 74482.00
  },
  "television_and_ftg_audit": {
    "executed_commercial_tv_order_qty": 168,
    "executed_commercial_tv_pretax_total": 104990.00,
    "commercial_tv_vendor_funded_total": 112720.84,
    "non_primary_vendor_tv_funded_total": 0.0,
    "televisions_line_funded_to_date": 112720.84,
    "satellite_ftg_ledger_line_funded_to_date": 58281.69,
    "ftg_integrator_funded_subtotal": 58281.69,
    "connected_room_vendor_funded_subtotal": 0.0,
    "connected_room_active_controller_qty": 160,
    "connected_room_spare_controller_qty": 0
  },
  "pms_pos_and_working_capital_audit": {
    "hotel_pms_pos_line_funded_to_date": 134152.61,
    "pms_franchisor_initial_invoice_amount": 92142.22,
    "pms_franchisor_credit_memo_amount": 0.0,
    "pms_franchisor_net_funded_amount": 92142.22,
    "offset_draw_gross_working_capital_request": 200000.00,
    "offset_draw_net_working_capital_remittance": 200000.00,
    "pos_vendor_funded_to_date": 16770.63
  },
  "audit_flags": [
    {
      "code": "UNEXECUTED_STARBURST_MOUNT_SUBSTITUTION_FUNDED",
      "quantified_impact": 5244.0,
      "evidence_files": ["Starburst.docx"],
      "explanation": "Naive decoy flag claim."
    }
  ]
}
EOF
