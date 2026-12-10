#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
echo '{}' > "${WORKSPACE_DIR}/output/counterfactual_matrix.json"
