#!/usr/bin/env bash
set -euo pipefail

mkdir -p /logs/verifier

# Tamper check on all read-only input files
if ! sha256sum -c /etc/loaddata_input_sha256.txt >/logs/verifier/sha256_check.log 2>&1; then
  echo "TAMPER DETECTED: read-only input files were modified" >&2
  cat /logs/verifier/sha256_check.log >&2
  cat <<'EOF' > /logs/verifier/reward.json
{
  "reward": 0.0,
  "artifact_mutated": 1
}
EOF
  exit 0
fi

python3 /tests/grade.py
