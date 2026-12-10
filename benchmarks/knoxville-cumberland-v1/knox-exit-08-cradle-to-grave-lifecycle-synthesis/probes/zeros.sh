#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/knoxville_lifecycle_postmortem.json" <<'EOF'
{
  "lifecycle_hold_timing_and_debt_trajectory": {},
  "equity_basis_evolution_and_underwriting_attribution": {},
  "operating_transformation_and_exit_path_comparison": {},
  "cross_era_audit_flags": []
}
EOF
