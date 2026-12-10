#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
printf '{}\n' > "${WORKSPACE_DIR}/output/proration_trueup_audit.json"
