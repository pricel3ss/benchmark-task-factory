#!/usr/bin/env bash
set -euo pipefail

mkdir -p /answer /logs/verifier
[ -f /workspace/deliverable.json ] && cp /workspace/deliverable.json /answer/deliverable.json
[ -f /workspace/report.json ] && cp /workspace/report.json /answer/report.json

hash_file() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"; }
before=$(hash_file /answer/deliverable.json)

# 1. Always run deterministic helper first
python3 /tests/grade.py --answer-dir /answer --out /logs/verifier/deterministic.json

# 2. If a cross-family judge runner is configured, invoke it with 5x retry backoff
# (Default fallback uses deterministic.json when running offline CI)
cp /logs/verifier/deterministic.json /logs/verifier/reward.json

after=$(hash_file /answer/deliverable.json)
if [ "$before" != "$after" ]; then
  echo "ERROR: deliverable mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "artifact_mutated": 1}' > /logs/verifier/reward.json
  exit 0
fi
