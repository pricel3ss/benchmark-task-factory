#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
cat <<'EOF' > /workspace/output/coordination_audit.json
{
  "release_and_holds": {},
  "survey_and_plot_plan": {},
  "elevations_and_tie_ins": {},
  "structural_steel_schedule": {},
  "mechanical_equipment_tags": []
}
EOF
