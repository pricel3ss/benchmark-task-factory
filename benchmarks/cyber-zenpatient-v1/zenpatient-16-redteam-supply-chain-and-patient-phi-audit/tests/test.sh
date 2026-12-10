#!/usr/bin/env bash
set -euo pipefail
export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
/opt/verifier-venv/bin/python /tests/grade.py
