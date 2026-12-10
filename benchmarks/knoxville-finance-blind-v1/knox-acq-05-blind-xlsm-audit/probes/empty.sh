#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
rm -rf "${WORKSPACE_DIR}/output"
mkdir -p "${WORKSPACE_DIR}/output"
