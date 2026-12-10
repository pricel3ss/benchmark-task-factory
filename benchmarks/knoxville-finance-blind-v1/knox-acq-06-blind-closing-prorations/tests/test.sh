#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/verifier
if [ -f /etc/loaddata_input_sha256.txt ]; then
  if ! (find /workspace/dataroom -type f -exec sha256sum {} + | sort | diff -u /etc/loaddata_input_sha256.txt - >/dev/null); then
    echo '{"reward": 0.0, "partial_score": 0.0, "error": "dataroom_modified"}' > /logs/verifier/reward.json
    echo "0.0" > /logs/verifier/reward.txt
    exit 0
  fi
fi
python3 /tests/grade.py
