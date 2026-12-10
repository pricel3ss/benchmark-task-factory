#!/usr/bin/env bash
set -euo pipefail
cat <<'EOF' > /workspace/deliverable.json
{"ok": true}
EOF
cat <<'EOF' > /workspace/report.json
{"summary": "Reference oracle deliverable.", "sources": [], "assumptions": [], "open_questions": []}
EOF
