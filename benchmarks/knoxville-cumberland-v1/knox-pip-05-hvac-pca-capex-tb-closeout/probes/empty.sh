#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
rm -f "${WORKSPACE}/deliverables/hvac_pca_to_closeout_audit.json"
