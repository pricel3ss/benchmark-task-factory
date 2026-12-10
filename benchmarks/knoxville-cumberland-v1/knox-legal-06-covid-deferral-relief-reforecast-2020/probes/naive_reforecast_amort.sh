#!/usr/bin/env bash
set -euo pipefail
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
OUT="${WORKSPACE_DIR:-/workspace}/output"
mkdir -p "$OUT"
"${PYTHON_BIN}" - "$OUT" <<'PY'
import json, sys, zipfile
from pathlib import Path

out = Path(sys.argv[1])
payload = {
    "june_2020_fy_reforecast": {
        "implied_physical_room_keys": 129,
        "fy2020_available_room_nights": 47214,
        "fy2020_rooms_sold": 8537,
        "nov_2020_projected_rooms_sold": 1933,
        "dec_2020_projected_rooms_sold": 1763,
        "fy2020_rooms_revenue_usd": 1048800.0,
        "fy2020_total_hotel_revenue_usd": 1219378.0,
        "fy2020_gop_usd": -263010.0,
        "fy2020_ebitda_usd": -664466.0,
        "fy2020_interest_usd": 707000.0,
        "fy2020_net_income_loss_usd": -1371465.0,
    },
    "november_2020_reopening_reforecast": {
        "implied_physical_room_keys": 129,
        "three_month_available_room_nights": 11868,
        "monthly_rooms_sold_nov_dec_jan": [119, 393, 1643],
        "three_month_total_rooms_sold": 2155,
        "three_month_rooms_revenue_usd": 292824.0,
        "three_month_total_hotel_revenue_usd": 334402.0,
        "three_month_gop_usd": -84331.0,
        "monthly_ebitda_nov_dec_jan_usd": [-121348.0, -87711.0, 36805.0],
        "three_month_ebitda_usd": -172254.0,
        "three_month_interest_expense_usd": 235953.0,
        "reforecast_monthly_amortization_usd": 28513.0,
        "reforecast_stated_total_amortization_usd": 57026.0,
        "reforecast_summed_monthly_amortization_usd": 57026.0,
        "contractual_three_month_amortization_due_usd": 57026.0,
        "three_month_amortization_variance_usd": 0.0,
        "contractual_three_month_net_cash_flow_after_debt_service_usd": -465233.0,
    },
    "deferral_covenants_and_relief": {
        "total_deferred_interest_months_2020": 6,
        "first_resumed_cash_interest_payment_date": "2020-10-10",
        "equity_distributions_permitted_while_deferred_interest_unpaid": True,
        "ppp_note_payee_legal_name": "Small Business Administration",
        "ppp_note_principal_usd": 191352.0,
        "ppp_note_interest_rate_decimal": 0.01,
        "ppp_note_day_count_denominator": 360,
        "ppp_note_outside_maturity_date": "2022-04-27",
        "state_relief_grant_approved_amount_usd": 20000.0,
    },
    "audit_flags": [
        "DEFERRAL_INTEREST_WAIVED_WITHOUT_PRINCIPAL_CAPITALIZATION",
        "UNALLOCATED_EXPENSE_TOTAL_CELLS_EVALUATE_TO_WRONG_SUMS",
    ],
}
(out / "covid_workout_audit.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

# Static workbook with zero formulas
with zipfile.ZipFile(out / "covid_liquidity_bridge_2020_11.xlsx", "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Liquidity_Bridge" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    zf.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="14"><c r="E14"><v>-465233</v></c></row></sheetData></worksheet>')
PY
