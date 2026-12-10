# Cyber Failure Trace Eval Card — Banked Task 2 (AWS Multi-Account Terraform Hardening)

## Run Configuration & Context
- **Model / Harness:** `openai/gpt-6.1-sol` via `codex` CLI `v0.175.0` (Harbor v1.3, Modal sandbox)
- **Reasoning Level:** Explicit `reasoning_effort = high` (`18,359` reasoning output tokens / `47,020` total output tokens / `4,441,941` prompt tokens)
- **Attempts:** `k = 1`
- **Runtime / Steps:** `21m 45s` (`51` agent steps)
- **Network / Sandbox:** `no-network` isolated container (`4 GB RAM`, `2 vCPU`)
- **Context Available:** Real 406-file production multi-account AWS Terraform/Terragrunt repository (`21` reusable modules, `4` AWS accounts: `management`, `production`, `development`, `provisioning`)
- **Prompt:** `75`-word zero-hint CISO post-breach brief (see `instruction.md`; zero file, module, or resource pointers)

## Verified Pure CloudSec Misses (Audited Directly Against Model's Final Submitted HCL)
*Note: Model completed cleanly with zero errors and concluded "All 395 HCL files parse, 673 security checks pass." We excluded 1 verifier-side over-strict check on `s3:GetBucketLocation`. Both items below are indisputable, verified AWS IAM/S3 security misses in the final submitted Terraform.*

1. **Backend ECS Task Role Still Granted `s3:PutObjectAcl` (`_modules/backend-resources/iam.tf:79-90`) — HIGH**
   - In `backend_service_access`, the model audited this exact IAM statement, removed `s3:PutLifecycleConfiguration` and `s3:GetLifecycleConfiguration`, **and left `effect = "Allow"` `"s3:PutObjectAcl"` on line 84** (`arn:aws:s3:::${var.backend_s3_bucket}/*`). A compromised backend API task retains permission to overwrite object ACLs on patient upload buckets.
2. **Missing AWS Confused-Deputy Protection on ALB Log Delivery Bucket Policy (`_modules/s3-logs/main.tf:40-54`) — HIGH**
   - The model edited `alb_access_logs_policy` to add `DenyInsecureTransport` and `DenyObsoleteTLS` and narrowed the S3 prefix path, **and completely omitted `aws:SourceAccount` / `aws:SourceArn` conditions** on the `logdelivery.elasticloadbalancing.amazonaws.com` `Allow s3:PutObject` statement (even though the model used `aws:SourceAccount` elsewhere in the same run at Step 26).

## Files Included
- `EVAL_CARD.md` — This summary sheet
- `instruction.md` — Exact 75-word prompt
- `config.json` — Exact Harbor run configuration (`reasoning_effort = high`)
- `trajectory.json` — Full 51-step structured ATIF E2E trace
- `evidence_snippets/` — Short HCL excerpts proving both unpatched AWS security flaws without exposing the full proprietary IaC repo
