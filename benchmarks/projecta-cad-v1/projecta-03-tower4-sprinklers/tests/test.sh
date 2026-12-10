#!/usr/bin/env bash
set -euo pipefail

mkdir -p /logs/verifier

# Verify read-only inputs were not tampered with
if ! sha256sum -c /etc/loaddata_input_sha256.txt > /logs/verifier/sha256_check.log 2>&1; then
  echo "INPUT TAMPERING DETECTED"
  cat /logs/verifier/sha256_check.log
  echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > /logs/verifier/reward.json
  echo "0.0" > /logs/verifier/reward.txt
  exit 0
fi

python3 /tests/grade.py
