#!/usr/bin/env bash
set -euo pipefail
# Held-out reference solution. Derives every figure from /workspace/deal; nothing is copied from the key.
python3 "$(dirname "$0")/solve.py"
