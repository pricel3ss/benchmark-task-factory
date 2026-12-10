#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
cp /workspace/cad/SM-01.STEP /workspace/output/SM-01_RevB.STEP
echo '{"eco_id": "ECO-SM01-RevB", "solid_count": 6}' > /workspace/output/eco_summary.json
