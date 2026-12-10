#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/marriott_note_payoff_audit.json" <<'EOF'
{
  "contract_parameters": {},
  "pipeline_qualification": [],
  "principal_and_payoff_as_of_2025_08_15": {},
  "wire_and_recourse_audit": {}
}
EOF
echo "# Stub Memo" > "${WS}/deliverables/guarantor_liability_memo.md"
