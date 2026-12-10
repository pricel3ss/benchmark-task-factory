#!/usr/bin/env bash
set -euo pipefail

WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
SOL_DIR="$(cd "$(dirname "$0")" && pwd)"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

WORKSPACE="${WORKSPACE}" "${PYTHON_BIN}" "${SOL_DIR}/solve.py"
