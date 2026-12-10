#!/usr/bin/env bash
set -euo pipefail

mkdir -p /answer /logs/verifier

if [ -f /etc/loaddata_input_sha256.txt ]; then
  if ! sha256sum -c /etc/loaddata_input_sha256.txt > /logs/verifier/sha256_check.log 2>&1; then
    echo "ERROR: read-only input tampering detected; forcing reward 0.0" >&2
    cat /logs/verifier/sha256_check.log >&2
    echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > /logs/verifier/reward.json
    echo '{"reward": 0.0, "tamper_detected": true, "rows": []}' > /logs/verifier/reward_detail.json
    exit 0
  fi
fi

[ -f /workspace/output/inspection_exposure_audit.json ] && cp /workspace/output/inspection_exposure_audit.json /answer/inspection_exposure_audit.json

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  else
    shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  fi
}

before_h=$(hash_file /answer/inspection_exposure_audit.json)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/grade.py" --answer-dir /answer --out /logs/verifier/reward.json
after_h=$(hash_file /answer/inspection_exposure_audit.json)

if [ "$before_h" != "$after_h" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > /logs/verifier/reward.json
  exit 0
fi
