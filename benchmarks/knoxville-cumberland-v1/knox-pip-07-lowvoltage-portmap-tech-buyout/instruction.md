# Hospitality Technology Buyout & Connected Room Port-Map Commissioning Audit

## Role & Context
You are a **Hospitality IT Commissioning & PIP Technology Buyout Auditor** retained by ownership of **The Cumberland House, Tapestry Collection by Hilton** (formerly Four Points by Sheraton Knoxville Cumberland House; 1109 White Avenue, Knoxville, TN) as of **`2021-04-15`**.

During the property improvement plan (PIP) conversion, ownership carved out the hospitality technology stack—low-voltage structured cabling, Connected Room edge controllers, guestroom/public Wi-Fi, electronic RFID/BLE locksets, property management system (PMS), point-of-sale (POS), guestroom telephones, background music/AV, commercial televisions, and Free-to-Guest (FTG) satellite distribution—into owner-direct buyout packages funded across construction loan draws.

All staged project files are located under `/workspace/deal/`. An XML-level workbook utility (`xl`, installed at `/usr/local/bin/xl` and `/opt/xl/xl.py`) and headless LibreOffice Calc are available in the environment.

You must produce **two deliverables**:
1. **`/workspace/deliverables/connected_room_port_map_repaired.xlsm`** — A repaired, live-formula macro-enabled Connected Room MDF patch-panel port-map workbook.
2. **`/workspace/deliverables/hotel_tech_stack_audit.json`** — A structured commissioning and financial reconciliation audit covering the port map, Fluke cable certifications, locksets/key counts, Wi-Fi, televisions/FTG/Connected Room, PMS/POS/working-capital offsets, and material audit findings.

---

## Part 1 — Connected Room Port-Map Workbook Repair (`connected_room_port_map_repaired.xlsm`)

Locate the macro-enabled Connected Room port-map workbook under `/workspace/deal/` and write a repaired copy to `/workspace/deliverables/connected_room_port_map_repaired.xlsm` subject to all of the following engineering and workbook-integrity rules:

1. **Preserve `.xlsm` Package Integrity (Direct XML Editing Only)**:
   - Edit the workbook at the XML level (for example using `xl set` followed by `xl recalc --write`) so existing styles, comments, drawings, and data-validation definitions remain intact. **Do not** re-save the `.xlsm` deliverable through `openpyxl` or LibreOffice format conversion.
2. **Preserve Physical Patch-Panel Ordering & Recorded Field Survey Entries**:
   - Keep all patch-panel rows in their existing `JACK#` sequence (do **not** sort rows).
   - Do **not** alter any non-whitespace `JACK#`, `CERTIFICATION FLUKE TEST ID#`, `MDF/IDF FLOOR`, or non-whitespace `ROOM #` values recorded in the workbook; physical field-survey discrepancies against the Fluke certification report require on-site continuity toning and must be reported in `hotel_tech_stack_audit.json` rather than overwritten in the workbook.
   - For unassigned spare patch-panel ports whose `ROOM #` cell contains whitespace-only characters, either clear the whitespace-only `ROOM #` cells or guard against whitespace in your formula so every unassigned spare port evaluates to `""` (empty string).
3. **Dynamic Order-Independent `TV*` Formula Repair**:
   - Every populated patch-panel port row must contain a **live spreadsheet formula** (no static hardcoded letter strings) in the `TV*` column that:
     - Evaluates to `""` (empty string) whenever the row's trimmed `ROOM #` is empty; and
     - Otherwise dynamically computes the 1-based cumulative occurrence count `k` of that row's `ROOM #` from the first data row down through the current row (inclusive), and outputs the sequential uppercase letter for occurrence `k` (`"A"` for the 1st drop assigned to that `ROOM #`, `"B"` for the 2nd, `"C"` for the 3rd, ..., continuing sequentially through `"Z"` for higher multi-drop counts on public or infrastructure labels), regardless of whether ports sharing a `ROOM #` are adjacent or non-adjacent on the patch panel.
   - Ensure **zero** `#REF!`, `#NAME?`, `#VALUE!`, `#N/A`, or Calc formula errors remain anywhere in the workbook (including trailing unused template rows below the populated patch-panel ports, which must evaluate cleanly to `""` via live error-free formulas or cleared empty cells), and refresh stored formula results via `xl recalc --write`.

---

## Part 2 — Hospitality Tech Stack & Draw Reconciliation (`hotel_tech_stack_audit.json`)

Reconcile the repaired port map, the **latest cumulative Fluke cable certification report**, the **approved / latest executed vendor contracts and database schedules** (screening out superseded drafts and unexecuted proposals), and the **latest construction loan draw tracking schedule** in `/workspace/deal/` as of `2021-04-15`.

Write valid UTF-8 JSON to `/workspace/deliverables/hotel_tech_stack_audit.json` matching the exact schema below. Round all monetary values to **2 decimal places** (standard USD floats; represent credits/deductions as negative numbers where indicated) and integer counts as JSON integers:

```json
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
  "audit_flags": [
    {
      "code": "TAXONOMY_CODE",
      "quantified_impact": 0.0,
      "evidence_files": ["basename_or_relative_path.pdf"],
      "explanation": "Concise factual audit note."
    }
  ]
}
```

### Field Definitions & Conventions
- **`port_map_audit`**:
  - `total_patch_panel_ports`, `assigned_port_count`, `unassigned_spare_port_count`: Total numbered MDF patch-panel ports in the port-map table, ports with a non-empty trimmed `ROOM #`, and unassigned spare ports with an empty trimmed `ROOM #`.
  - `assigned_guestroom_drop_count`, `distinct_port_map_guestroom_count`, `assigned_non_guestroom_drop_count`: Count of assigned ports whose trimmed `ROOM #` is a numeric guestroom number, distinct numeric guestroom numbers present in `ROOM #`, and assigned ports with non-numeric public/infrastructure `ROOM #` labels.
  - `repaired_label_a_count`, `repaired_label_b_count`, `repaired_label_c_or_higher_count`: Counts across all populated MDF patch-panel ports evaluating to `"A"`, `"B"`, and `"C"` through `"Z"` respectively in the repaired port map.
  - `certified_cable_count_latest_report`: Total certified `Cable ID` entries in the latest cumulative Fluke DTX-1800 certification report.
  - `fluke_to_room_mismatch_port_count`: Count of patch-panel ports whose Fluke test ID encodes a 3-digit guestroom number (`RM###` / `RN###`) that disagrees with the 3-digit number recorded in `ROOM #`.
  - `duplicate_fluke_id_count`: Count of distinct non-empty Fluke test ID strings that appear on more than one patch-panel port.
  - `certified_cables_missing_from_port_map_sorted`: Sorted list of `Cable ID` strings (as printed in the latest cumulative Fluke certification report, matching Fitness IDs ignoring leading zeros such as `FIT01` = `FIT1`) that are certified in the Fluke report but absent from the port map's Fluke test ID column.
- **`lockset_and_key_count_audit`**:
  - `authoritative_guestroom_count`: Post-conversion guestroom count established by the Saflok System 6000 database design, door hardware list, Wi-Fi schedule, and Fluke certification log.
  - `draw_schedule_header_key_count`: Property key count displayed in the header block of the construction loan draw tracking schedule `Summary` tab.
  - `guestroom_key_count_variance`: Signed integer difference (`authoritative_guestroom_count - draw_schedule_header_key_count`).
  - `boh_locks_removed_in_latest_design_count`: Number of Back-of-House lock locations removed between the initial and revised Saflok System 6000 database design workbooks.
  - `lockset_vendor_gross_credit_memos_total` (negative float), `lockset_vendor_restocking_fee_billed` (positive float), `lockset_vendor_net_return_adjustment` (negative float = gross credit memos plus restocking fee invoice), and `lockset_vendor_net_funded_to_date` (net cumulative amount funded to the lockset vendor across the draw schedule `Draw Detail` ledger).
- **`wifi_network_audit`**:
  - Extracted from the **approved** Guest-Tek UnoNet Exhibit 9 pricing proposal (`contract_term_months`, `guestroom_ap_count`, `non_guestroom_ap_count` summing public-space, back-of-house, and meeting/conference access points, `total_meraki_ap_license_count`, `monthly_support_charge`, `total_support_over_term`) and cumulative HSIA installation spend funded to Guest-Tek under the `IT/Technology` draw category (`wifi_vendor_hsia_funded_to_date`).
- **`television_and_ftg_audit`**:
  - `executed_commercial_tv_order_qty` & `executed_commercial_tv_pretax_total`: Total commercial TV units and pre-tax order total on the latest executed Guest-Tek television purchase order revision.
  - `commercial_tv_vendor_funded_total`, `non_primary_vendor_tv_funded_total`, `televisions_line_funded_to_date`: Cumulative amounts funded under the `Televisions` draw category to the primary commercial TV vendor, to any supplemental retail vendor, and in total.
  - `satellite_ftg_ledger_line_funded_to_date`, `ftg_integrator_funded_subtotal`, `connected_room_vendor_funded_subtotal`: Total funded on the draw schedule's `DirecTV` summary line, decomposed into actual satellite FTG integrator invoices versus Connected Room edge-controller vendor invoices booked under that line.
  - `connected_room_active_controller_qty` & `connected_room_spare_controller_qty`: Active and spare Edge Controller quantities on the executed Connected Room Bill of Materials.
- **`pms_pos_and_working_capital_audit`**:
  - `hotel_pms_pos_line_funded_to_date`: Cumulative net amount funded on the `Hotel PMS/MICROS` draw category.
  - `pms_franchisor_initial_invoice_amount` (positive), `pms_franchisor_credit_memo_amount` (negative), `pms_franchisor_net_funded_amount` (net positive): Direct franchisor OnQ PMS software/implementation billing, subsequent credit memo, and net franchisor PMS spend in `Draw Detail`.
  - `offset_draw_gross_working_capital_request` & `offset_draw_net_working_capital_remittance`: Gross working-capital draw request on the loan draw against which ownership netted the franchisor PMS credit memo, and the resulting net working-capital wire remittance after deducting that credit memo.
  - `pos_vendor_funded_to_date`: Cumulative amount funded to the POS vendor (`Agilysys`) across `Draw Detail`.

### `audit_flags` Taxonomy (Include Only Verified Findings; Maximum 6 Flags)
Include **only** findings that are factually supported by the staged dataroom documents (at most **6** flags; do not pad with unverified flags). Each flag's `code` must be chosen from the alphabetized taxonomy below, with `quantified_impact` reported as a positive number per the parenthetical definition:

- `CONNECTED_ROOM_COMMINGLED_IN_SATELLITE_LINE` — Connected Room edge-controller deployment invoice classified inside the construction draw schedule's satellite Free-to-Guest ledger category rather than separated from satellite integrator charges (`quantified_impact` = Connected Room invoice dollar amount booked inside the satellite ledger category).
- `DRAW_HEADER_GUESTROOM_KEY_COUNT_MISMATCH` — Construction draw tracking schedule header key count disagrees with the authoritative post-conversion guestroom count across the lockset database, Wi-Fi schedule, and Fluke certification log (`quantified_impact` = absolute guestroom key-count difference).
- `LOCKSET_DEPOSIT_UNCREDITED_ON_FINAL_STATEMENT` — Lockset vendor's initial rush deposit was omitted from vendor account statements and double-funded without deduction across subsequent shipment draw disbursements (`quantified_impact` = uncredited deposit dollar amount).
- `LOCKSET_SPLIT_INVOICE_AND_RETURN_RESTOCKING` — Lockset vendor single-invoice balance split across non-consecutive loan draws alongside multi-unit hardware return credit memos partially offset by a contractual restocking fee invoice (`quantified_impact` = absolute net return credit dollar amount after deducting the restocking fee invoice).
- `PMS_CREDIT_NETTED_AGAINST_WORKING_CAPITAL_WIRE` — Franchisor PMS deployment credit memo for unused travel and implementation days netted against a working-capital draw wire disbursement rather than refunded in cash (`quantified_impact` = absolute dollar amount of the franchisor PMS credit memo netted against working capital).
- `PORT_MAP_FORMULA_AND_FLUKE_RECONCILIATION_GAPS` — Patch-panel port map template contained broken `#REF!` / static-overwrite / adjacent-sort-only formulas, whitespace-padded spare ports, Fluke-to-room mismatches, duplicate Fluke IDs, and certified cables omitted from the map (`quantified_impact` = count of certified cables in the latest Fluke report omitted from the port map).
- `POS_DEPOSIT_EXCEEDED_SUBSEQUENT_INVOICES` — Point-of-sale vendor pro-forma deposit exceeded cumulative subsequent hardware, integration, and travel invoices funded under the PMS/POS ledger category (`quantified_impact` = excess unapplied deposit dollar balance).
- `SUPERSEDED_WIFI_SCHEDULE_AP_AND_SUPPORT_VARIANCE` — Superseded draft Wi-Fi proposal in the dataroom understates approved guestroom access-point count and overstates monthly recurring support relative to the approved Exhibit 9 schedule (`quantified_impact` = full contract-term cumulative recurring support dollar difference between the superseded draft and approved Exhibit 9 schedules).
- `TELEPHONE_SALES_TAX_DOUBLE_BILLED_ACROSS_DRAWS` — Low-voltage telephone vendor billed duplicate sales tax across the initial material deposit and final balance invoices funded in the IT/Technology draw ledger (`quantified_impact` = duplicate sales-tax dollar amount).
- `UNEXECUTED_STARBURST_MOUNT_SUBSTITUTION_FUNDED` — Television vendor invoiced and funded the unexecuted Starburst wall-mount substitution proposal instead of the executed Peerless flat/tilt mount order (`quantified_impact` = dollar difference between funded mounts and executed order).
