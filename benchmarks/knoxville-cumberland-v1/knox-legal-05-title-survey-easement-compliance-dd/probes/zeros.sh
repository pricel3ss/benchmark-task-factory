#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/seller_legal_diligence_matrix.json" <<'EOF'
{
  "title_survey_and_zoning": {},
  "recorded_2025_easement_audit": {},
  "franchise_rooms_and_litigation": {},
  "health_permits_and_classifications": {}
}
EOF
echo "# Stub Memo" > "${WS}/deliverables/curative_disclosure_memo.md"
