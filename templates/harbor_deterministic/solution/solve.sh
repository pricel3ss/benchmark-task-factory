#!/usr/bin/env bash
set -euo pipefail
# Held-out Oracle reference solution (must pass 5/5 CI runs; NEVER mounted in agent container).
cat <<'EOF' > /workspace/output.json
{"ok": true}
EOF
cat <<'EOF' > /workspace/report.json
{"summary": "Reference oracle solution.", "assumptions": [], "open_questions": []}
EOF
