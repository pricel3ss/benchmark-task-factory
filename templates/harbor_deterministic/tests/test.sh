#!/usr/bin/env bash
set -euo pipefail

mkdir -p /answer /logs/verifier
[ -f /workspace/output.json ] && cp /workspace/output.json /answer/output.json
[ -f /workspace/report.json ] && cp /workspace/report.json /answer/report.json

hash_file() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"; }
before=$(hash_file /answer/output.json)

python3 /tests/grade.py --answer-dir /answer --out /logs/verifier/reward.json

after=$(hash_file /answer/output.json)
if [ "$before" != "$after" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "artifact_mutated": 1}' > /logs/verifier/reward.json
  exit 0
fi
