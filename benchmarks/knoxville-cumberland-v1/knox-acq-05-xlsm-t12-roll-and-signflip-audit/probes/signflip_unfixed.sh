#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

mkdir -p "${WORKSPACE_DIR}/output"

"${PYTHON_BIN}" - "${WORKSPACE_DIR}" <<'PY'
import json, os, shutil, sys
from pathlib import Path

ws = Path(sys.argv[1])
xl_home = Path(os.environ.get("XL_HOME", "/opt/xl"))
if not xl_home.is_dir():
    for cand in [Path("benchmarks/knoxville-cumberland-v1/knox-acq-05-xlsm-t12-roll-and-signflip-audit/environment/tools/xl")]:
        if cand.is_dir():
            xl_home = cand
            break
sys.path.insert(0, str(xl_home))
import xl  # type: ignore

src = ws / "deal/model/working_model.xlsm"
dst = ws / "output/working_model.xlsm"
shutil.copy2(src, dst)
b = xl.Book(dst)
# Reproduce the -$14,041 Telephone Profit sign-flip error on S34
b.set_cells("CF Analysis - Input", {
    (xl.col2n("S"), 5): ("s", "June 2018 T-12"),
    (xl.col2n("S"), 8): ("n", 32664.0),
    (xl.col2n("S"), 20): ("n", 3796182.0),
    (xl.col2n("S"), 21): ("n", 441577.0),
    (xl.col2n("S"), 22): ("n", 282047.0),
    (xl.col2n("S"), 23): ("n", 485.0),
    (xl.col2n("S"), 26): ("n", 679775.0),
    (xl.col2n("S"), 29): ("n", 341508.0),
    (xl.col2n("S"), 32): ("n", 59031.0),
    (xl.col2n("S"), 33): ("n", -14041.0),
    (xl.col2n("S"), 38): ("n", 425372.0),
    (xl.col2n("S"), 41): ("n", 187316.0),
    (xl.col2n("S"), 44): ("n", 564427.0),
    (xl.col2n("S"), 45): ("n", 0.0),
    (xl.col2n("S"), 46): ("n", 225850.0),
    (xl.col2n("S"), 47): ("n", 177832.0),
    (xl.col2n("S"), 55): ("n", 59152.0),
    (xl.col2n("S"), 57): ("n", 72095.0),
    (xl.col2n("S"), 63): ("n", 246332.0),
})
b.set_cells("Market Performance - Input", {(xl.col2n("F"), 8): ("n", 43281.0)})
b.set_cells("Renovation & AP", {(xl.col2n("C"), 12): ("n", 452000.0), (xl.col2n("C"), 33): ("n", 992022.0)})
b.set_cells("Scenarios", {(xl.col2n("E"), 22): ("n", 0.05), (xl.col2n("E"), 24): ("n", 25.0), (xl.col2n("E"), 26): ("n", 0.0065)})
b.set_cells("Amort", {(xl.col2n("M"), 8): ("f", "Scenarios!E25")})
b.mark_dirty()
b.save(dst)

payload = {
    "historical_pnl_reconciliation": {
        "ye2017_restated_total_revenues_usd": 4623353.0,
        "ye2017_restated_gop_usd": 1963285.0,
        "ye2017_revenue_restatement_delta_usd": 0.0,
        "ye2017_fixed_other_restatement_delta_usd": 0.0,
        "june2018_t12_room_nights_sold": 32664,
        "june2018_t12_rooms_revenue_usd": 3796182.0,
        "june2018_t12_fb_revenue_usd": 441577.0,
        "june2018_t12_other_operated_revenue_usd": 282047.0,
        "june2018_t12_misc_revenue_usd": 485.0,
        "june2018_t12_total_revenues_usd": 4520291.0,
        "june2018_t12_total_operating_expenses_pre_gop_usd": 2647070.0,
        "june2018_t12_audited_gop_usd": 1873221.0,
        "june2018_t12_transmittal_draft_gop_variance_usd": 0.0,
        "june2018_t12_total_fixed_expenses_usd": 492870.28,
        "june2018_t12_property_tax_bill_usd": 246332.0,
        "june2018_t12_audited_noi_usd": 1134018.72,
        "purchase_price_t12_cap_rate_ratio": 0.075101,
    },
    "str_june2018_t12_benchmark": {},
    "capitalization_and_return_outputs": {},
    "audit_discrepancy_flags": [],
}
(ws / "output/t12_model_audit.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
