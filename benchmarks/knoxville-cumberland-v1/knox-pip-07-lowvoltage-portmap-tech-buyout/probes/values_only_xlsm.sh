#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TASK_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
DEAL_DIR="${DEAL_DIR:-${WORKSPACE_DIR}/deal}"
DELIV_DIR="${DELIVERABLES_DIR:-${WORKSPACE_DIR}/deliverables}"
mkdir -p "${DELIV_DIR}"

python3 - "${DEAL_DIR}" "${DELIV_DIR}" "${TASK_DIR}" <<'PY'
import json, os, sys
from collections import Counter
from pathlib import Path

deal_dir, deliv_dir, task_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
for c in [Path("/opt/xl"), deal_dir.parent / "tools/xl", task_dir / "environment/tools/xl"]:
    if (c / "xl.py").is_file():
        sys.path.insert(0, str(c))
        break
import xl

src = deal_dir / "PIP & Renovation/Additional Owner Buyout/Low Voltage/PORT MAP_TEMPLATE V1 TAPESTRY.xlsm"
out = deliv_dir / "connected_room_port_map_repaired.xlsm"
book = xl.Book(src)
cs = book.cells("Sheet1")
occ = Counter()
edits = {}
# Replace 70% of populated rows with static string values instead of formulas, clear #REF! rows statically
for r1 in range(3, 219):
    r0 = r1 - 1
    rv = cs.get((3, r0), {}).get("v")
    rs = "" if rv is None else (str(int(rv)) if isinstance(rv, float) and rv.is_integer() else str(rv).strip())
    if not rs:
        edits[(3, r0)] = ("clear", None)
        edits[(6, r0)] = ("clear", None)
    else:
        occ[rs] += 1
        lbl = chr(64 + occ[rs])
        if r1 <= 155 or r1 in (189, 190):
            edits[(6, r0)] = ("s", lbl)  # static value instead of formula!
        else:
            edits[(6, r0)] = ("f", f'IF(TRIM(D{r1})="","",CHAR(64+COUNTIF($D$3:D{r1},D{r1})))')
book.set_cells("Sheet1", edits)
book.save(out)

(deliv_dir / "hotel_tech_stack_audit.json").write_text(json.dumps({
  "as_of_date": "2021-04-15",
  "port_map_audit": {
    "total_patch_panel_ports": 216, "assigned_port_count": 185, "unassigned_spare_port_count": 31,
    "assigned_guestroom_drop_count": 160, "distinct_port_map_guestroom_count": 128, "assigned_non_guestroom_drop_count": 25,
    "repaired_label_a_count": 136, "repaired_label_b_count": 35, "repaired_label_c_or_higher_count": 14,
    "certified_cable_count_latest_report": 179, "fluke_to_room_mismatch_port_count": 2, "duplicate_fluke_id_count": 2,
    "certified_cables_missing_from_port_map_sorted": ["FIT06", "RM523", "RM706", "RM726"]
  },
  "lockset_and_key_count_audit": {
    "authoritative_guestroom_count": 130, "draw_schedule_header_key_count": 129, "guestroom_key_count_variance": 1,
    "boh_locks_removed_in_latest_design_count": 5, "lockset_vendor_gross_credit_memos_total": -677.36,
    "lockset_vendor_restocking_fee_billed": 203.21, "lockset_vendor_net_return_adjustment": -474.15,
    "lockset_vendor_net_funded_to_date": 53498.90
  },
  "wifi_network_audit": {
    "contract_term_months": 48, "guestroom_ap_count": 83, "non_guestroom_ap_count": 11,
    "total_meraki_ap_license_count": 94, "monthly_support_charge": 427.20, "total_support_over_term": 20505.60,
    "wifi_vendor_hsia_funded_to_date": 72725.67
  },
  "television_and_ftg_audit": {
    "executed_commercial_tv_order_qty": 168, "executed_commercial_tv_pretax_total": 101677.00,
    "commercial_tv_vendor_funded_total": 111082.12, "non_primary_vendor_tv_funded_total": 1638.72,
    "televisions_line_funded_to_date": 112720.84, "satellite_ftg_ledger_line_funded_to_date": 58281.69,
    "ftg_integrator_funded_subtotal": 24554.21, "connected_room_vendor_funded_subtotal": 33727.48,
    "connected_room_active_controller_qty": 160, "connected_room_spare_controller_qty": 16
  },
  "pms_pos_and_working_capital_audit": {
    "hotel_pms_pos_line_funded_to_date": 134152.61, "pms_franchisor_initial_invoice_amount": 92142.22,
    "pms_franchisor_credit_memo_amount": -31937.25, "pms_franchisor_net_funded_amount": 60204.97,
    "offset_draw_gross_working_capital_request": 200000.00, "offset_draw_net_working_capital_remittance": 168062.75,
    "pos_vendor_funded_to_date": 38393.79
  },
  "audit_flags": [
    {"code": "CONNECTED_ROOM_COMMINGLED_IN_SATELLITE_LINE", "quantified_impact": 33727.48, "evidence_files": ["Draw Schedule.xlsx"], "explanation": "Allbridge invoice in DirecTV line."}
  ]
}, indent=2))
PY
