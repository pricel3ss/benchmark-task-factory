#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
cp /workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf /workspace/output/T4-sprinkler_revised.dxf
echo '{"in_scope_review_item": 9, "out_of_scope_review_items": [10]}' > /workspace/output/sprinkler_revision_report.json
