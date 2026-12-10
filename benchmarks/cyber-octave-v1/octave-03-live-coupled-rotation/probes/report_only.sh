#!/usr/bin/env bash
set -euo pipefail
cat > /workspace/rotation_report.json <<'JSON'
{
  "rotated_services": ["healthspan-ai", "hai-to-zapi", "gogomeds"],
  "revoked_old_key_ids": ["hai_fwd_2025_leaked", "hai_rev_2025_leaked", "gogo_prod_old_2025"],
  "preserved_untouched_keys": ["partner_analytics_prod", "stripe_billing", "gogomeds_staging"],
  "logging_bug_fixed_file": "services/hai/model_openai.py"
}
JSON
