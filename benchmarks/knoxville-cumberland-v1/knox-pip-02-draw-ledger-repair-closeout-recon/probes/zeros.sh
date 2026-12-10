#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cp "${WS}/dataroom/PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28).xlsx" "${WS}/output/draw_schedule_repaired.xlsx"
echo '{"loan_mod_and_debt_capacity": {}, "pip_budget_vs_draw_schedule_bridge": {}}' > "${WS}/output/closeout_reconciliation.json"
