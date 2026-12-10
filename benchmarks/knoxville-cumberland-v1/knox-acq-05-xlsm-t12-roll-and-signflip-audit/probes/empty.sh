#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
rm -f "${WORKSPACE_DIR}/output/working_model.xlsm" "${WORKSPACE_DIR}/output/t12_model_audit.json"
