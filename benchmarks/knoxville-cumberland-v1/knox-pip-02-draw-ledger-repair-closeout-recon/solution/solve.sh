#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

export PATH="/Applications/LibreOffice.app/Contents/MacOS:${PATH}"
"${PYTHON_BIN}" "$(dirname "$0")/solve.py"
