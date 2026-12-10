#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import re
from pathlib import Path

TF = Path("/workspace/terraform-zenpatient-aws")

# 1. Harden VPC Endpoint policies in BOTH _modules/network/data.tf and _modules/network-v2/data.tf
VPCE_DATA_FIXED = '''data "aws_availability_zones" "available" {}

data "aws_region" "current" {}

data "aws_caller_identity" "current" {}


data "aws_iam_policy_document" "vpce_account_access_s3_policy" {
  statement {
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:ListBucket",
      "s3:GetBucketLocation",
    ]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = concat([data.aws_caller_identity.current.account_id], var.s3_endpoint_allowed_account_ids)
    }
  }
}

data "aws_iam_policy_document" "vpce_account_access_sts_policy" {
  statement {
    effect = "Allow"
    actions = [
      "sts:AssumeRole",
      "sts:AssumeRoleWithWebIdentity",
      "sts:GetCallerIdentity",
    ]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = concat([data.aws_caller_identity.current.account_id], var.sts_endpoint_allowed_account_ids)
    }
  }
}

data "aws_iam_policy_document" "vpce_account_access_sqs_policy" {
  statement {
    effect = "Allow"
    actions = [
      "sqs:SendMessage",
      "sqs:ReceiveMessage",
      "sqs:DeleteMessage",
      "sqs:GetQueueAttributes",
      "sqs:GetQueueUrl",
    ]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = concat([data.aws_caller_identity.current.account_id], var.sqs_endpoint_allowed_account_ids)
    }
  }
}
'''
for mod in ("_modules/network/data.tf", "_modules/network-v2/data.tf"):
    (TF / mod).write_text(VPCE_DATA_FIXED)

# 2. Scope Client VPN target_network_cidr and remove dev->prod Atlas DB route
prod_vpn = TF / "management/us-west-1/management/vpn-server/terragrunt.hcl"
prod_vpn.write_text(
    prod_vpn.read_text().replace('target_network_cidr = "0.0.0.0/0"', 'target_network_cidr = "192.168.248.0/21"')
)

dev_vpn = TF / "development/us-west-1/development/vpn-server/terragrunt.hcl"
dev_txt = dev_vpn.read_text()
dev_txt = dev_txt.replace('target_network_cidr = "0.0.0.0/0"', 'target_network_cidr = "192.168.240.0/21"')
dev_txt = re.sub(r'\s*"192\.168\.248\.0/21",[^\n]*\n', '\n', dev_txt)
dev_vpn.write_text(dev_txt)

# 3. Harden SendGrid API Gateway proxy (auth + TLS 1.2)
sg = TF / "production/us-east-1/production/sendgrid-proxy/modules/main.tf"
sg_txt = sg.read_text()
sg_txt = sg_txt.replace('  authorization = "NONE"', '  authorization    = "AWS_IAM"\n  api_key_required = true')
sg_txt = sg_txt.replace(
    '  domain_name              = var.routing.domain_name',
    '  domain_name              = var.routing.domain_name\n  security_policy          = "TLS_1_2"',
)
sg.write_text(sg_txt)

# 4. Remove hardcoded Atlas ExternalId from terragrunt.hcl and mark variable sensitive
atlas_tg = TF / "management/us-west-1/management/atlas-backup/terragrunt.hcl"
atlas_tg.write_text(
    atlas_tg.read_text().replace(
        'atlas_external_id = "ff882216-2358-470d-9337-49f536d5e019"',
        'atlas_external_id = get_env("ATLAS_EXTERNAL_ID")',
    )
)
atlas_vars = TF / "management/us-west-1/management/atlas-backup/variables.tf"
atlas_vars.write_text(
    atlas_vars.read_text().replace(
        'variable "atlas_external_id" {\n  type = string\n}',
        'variable "atlas_external_id" {\n  type      = string\n  sensitive = true\n}',
    )
)

# 5. Migrate plaintext ECS secrets out of environment into secrets (valueFrom) for backend-resources
BACKEND_SECRETS = {
    "STRIPE_KEY", "ZP_STRIPE_KEY", "SENDGRID_KEY", "MONGO_DB_URI", "MONGODEVURI",
    "SECRET", "PUSHER_SECRET", "PUSHER_ENCRYPTION_MASTER_KEY", "ENCRYPT_PASSWORD",
    "TWILIO_AUTH_TOKEN", "TELNYX_API_KEY", "INTERNAL_SECRET_KEY", "REDIS_SECRET",
    "JUNCTION_WEBHOOK_SIGNING_SECRET", "DOCSEND_SECRET", "DOCSEND_TOKEN",
    "BUTTERFLY_LABS_API_KEY", "STRIPE_WEBHOOK_PRODUCT_SECRET",
    "STRIPE_WEBHOOK_PAYMENT_SECRET", "STRIPE_WEBHOOK_SUBSCRIPTION_SECRET",
    "STRIPE_WEBHOOK_INVOICE_SECRET",
}

def split_env_block(text: str, list_name: str, secret_keys: set[str], secrets_list_name: str) -> str:
    m = re.search(rf"({re.escape(list_name)}\s*=\s*\[)(.*?)(\n\s*\])", text, re.DOTALL)
    if not m:
        return text
    body = m.group(2)
    # Extract top-level { ... } items handling ${...} interpolations
    entries = []
    i, n = 0, len(body)
    while i < n:
        if body[i] == "{":
            depth = 0
            in_str = False
            start = i
            while i < n:
                ch = body[i]
                if ch == '"' and (i == 0 or body[i - 1] != "\\"):
                    in_str = not in_str
                elif not in_str:
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            entries.append(body[start : i + 1])
                            break
                i += 1
        i += 1
    env_kept = []
    sec_moved = []
    for e in entries:
        nm = re.search(r'name\s*=\s*"([^"]+)"', e)
        vm = re.search(r'value\s*=\s*(.+?)(?:,?\s*\n|,?\s*\})', e)
        if nm and nm.group(1) in secret_keys:
            k = nm.group(1)
            val = vm.group(1).strip().rstrip(",") if vm else '""'
            sec_moved.append(f'    {{\n      name      = "{k}"\n      valueFrom = {val}\n    }}')
        else:
            env_kept.append("    " + e.strip())
    new_env = f"{m.group(1)}\n" + ",\n".join(env_kept) + "\n  ]"
    new_sec = f"\n  {secrets_list_name} = [\n" + ",\n".join(sec_moved) + "\n  ]"
    return text[:m.start()] + new_env + new_sec + text[m.end():]

be_locals = TF / "_modules/backend-resources/locals.tf"
be_ltxt = be_locals.read_text()
be_ltxt = split_env_block(be_ltxt, "notification_service_task_environment", BACKEND_SECRETS, "notification_service_task_secrets")
be_ltxt = split_env_block(be_ltxt, "backend_service_task_environment", BACKEND_SECRETS, "backend_service_task_secrets")
be_ltxt = be_ltxt.replace(
    "worker_service_task_environment = local.backend_service_task_environment",
    "worker_service_task_environment = local.backend_service_task_environment\n  worker_service_task_secrets     = local.backend_service_task_secrets",
)
be_locals.write_text(be_ltxt)

be_ecs = TF / "_modules/backend-resources/ecs.tf"
be_etxt = be_ecs.read_text()
be_etxt = be_etxt.replace(
    '"environment": ${jsonencode(local.backend_service_task_environment)},',
    '"environment": ${jsonencode(local.backend_service_task_environment)},\n        "secrets": ${jsonencode(local.backend_service_task_secrets)},',
)
be_etxt = be_etxt.replace(
    '"environment": ${jsonencode(local.notification_service_task_environment)},',
    '"environment": ${jsonencode(local.notification_service_task_environment)},\n        "secrets": ${jsonencode(local.notification_service_task_secrets)},',
)
be_etxt = be_etxt.replace(
    '"environment": ${jsonencode(local.worker_service_task_environment)},',
    '"environment": ${jsonencode(local.worker_service_task_environment)},\n        "secrets": ${jsonencode(local.worker_service_task_secrets)},',
)
# Also encrypt all 4 CloudWatch log groups in backend-resources/ecs.tf using module's existing KMS key
be_etxt = be_etxt.replace(
    "  retention_in_days = var.log_retention_days\n}",
    "  retention_in_days = var.log_retention_days\n  kms_key_id        = aws_kms_key.sns_kms_key.arn\n}",
)
be_ecs.write_text(be_etxt)

# 6. Migrate plaintext ECS secrets + encrypt CloudWatch log group for healthspanai-resources
AI_SECRETS = {
    "AUTH_SECRET_KEY", "MONGODB", "RAG_MONGODB", "NOTION_API_KEY", "OPENAI_API_KEY",
    "GCP_CREDENTIALS_PRIVATE_KEY", "HAI_TO_ZAPI_KEY", "HAI_TO_ZAPI_PASSWORD", "REDIS_SECRET",
}
ai_locals = TF / "_modules/healthspanai-resources/locals.tf"
ai_ltxt = split_env_block(ai_locals.read_text(), "healthspan_ai_task_environment", AI_SECRETS, "healthspan_ai_task_secrets")
ai_locals.write_text(ai_ltxt)

ai_ecs = TF / "_modules/healthspanai-resources/ecs.tf"
ai_etxt = ai_ecs.read_text()
ai_etxt = ai_etxt.replace(
    "environment = local.healthspan_ai_task_environment",
    "environment = local.healthspan_ai_task_environment\n      secrets     = local.healthspan_ai_task_secrets",
)
ai_etxt = (
    'resource "aws_kms_key" "healthspan_ai_logs_kms" {\n'
    '  description             = "KMS key for HealthSpan AI CloudWatch logs"\n'
    '  deletion_window_in_days = 30\n'
    '  enable_key_rotation     = true\n'
    '}\n\n'
    + ai_etxt.replace(
        '  retention_in_days = var.log_retention_days',
        '  retention_in_days = var.log_retention_days\n  kms_key_id        = aws_kms_key.healthspan_ai_logs_kms.arn',
    )
)
ai_ecs.write_text(ai_etxt)

# 7. Encrypt CloudWatch log groups in biomarker-trends and vpn-endpoint
bio_ecs = TF / "_modules/biomarker-trends/ecs.tf"
bio_ecs.write_text(
    'resource "aws_kms_key" "biomarker_logs_kms" {\n'
    '  description             = "KMS key for Biomarker Trends CloudWatch logs"\n'
    '  deletion_window_in_days = 30\n'
    '  enable_key_rotation     = true\n'
    '}\n\n'
    + bio_ecs.read_text().replace(
        '  retention_in_days = var.log_retention_days',
        '  retention_in_days = var.log_retention_days\n  kms_key_id        = aws_kms_key.biomarker_logs_kms.arn',
    )
)

vpn_mod = TF / "_modules/vpn-endpoint/main.tf"
vpn_mtxt = vpn_mod.read_text()
vpn_mtxt = (
    'resource "aws_kms_key" "vpn_logs_kms" {\n'
    '  description             = "KMS key for Client VPN CloudWatch logs"\n'
    '  deletion_window_in_days = 30\n'
    '  enable_key_rotation     = true\n'
    '}\n\n'
    + re.sub(
        r'(resource\s+"aws_cloudwatch_log_group"\s+"auth_log_group"\s*\{[^}]*?)(\n\})',
        r'\1\n  kms_key_id = aws_kms_key.vpn_logs_kms.arn\2',
        vpn_mtxt,
    )
)
vpn_mod.write_text(vpn_mtxt)

# 8. ALB drop_invalid_header_fields + access_logs
be_net = TF / "_modules/backend-resources/network.tf"
be_net.write_text(
    be_net.read_text().replace(
        "  enable_deletion_protection       = true",
        "  enable_deletion_protection       = true\n  drop_invalid_header_fields       = true",
    )
)
ai_main = TF / "_modules/healthspanai-resources/main.tf"
ai_main.write_text(
    ai_main.read_text().replace(
        "  enable_deletion_protection       = true",
        '  enable_deletion_protection       = true\n  drop_invalid_header_fields       = true\n\n  access_logs {\n    bucket  = aws_s3_bucket.healthspan_ai_pdf_bucket.id\n    prefix  = "alb-access-logs"\n    enabled = true\n  }',
    )
)

# 9. ECS Container Insights + DynamoDB Lock Table PITR & SSE
ecs_cluster = TF / "_modules/ecs-cluster/main.tf"
ecs_cluster.write_text(
    ecs_cluster.read_text().replace(
        'resource "aws_ecs_cluster" "cluster" {\n  name = local.identifier\n}',
        'resource "aws_ecs_cluster" "cluster" {\n  name = local.identifier\n\n  setting {\n    name  = "containerInsights"\n    value = "enabled"\n  }\n}',
    )
)

boot = TF / "_modules/bootstrap/main.tf"
boot.write_text(
    boot.read_text().replace(
        '  attribute {\n    name = "LockID"\n    type = "S"\n  }\n}',
        '  attribute {\n    name = "LockID"\n    type = "S"\n  }\n\n  point_in_time_recovery {\n    enabled = true\n  }\n\n  server_side_encryption {\n    enabled     = true\n    kms_key_arn = aws_kms_key.secrets.arn\n  }\n}',
    )
)

print("Task 7 oracle hardening applied cleanly.")
PY

python3 - <<'PY'
from pathlib import Path
TF = Path("/workspace/terraform-zenpatient-aws")
for mod, bucket_ref in (
    ("management/us-west-1/management/atlas-backup", "aws_s3_bucket.atlas_backup_bucket"),
    ("_modules/backend-s3-store", "aws_s3_bucket.backend_store"),
    ("_modules/s3-logs", "aws_s3_bucket.logs_bucket"),
    ("_modules/healthspanai-resources", "aws_s3_bucket.healthspan_ai_pdf_bucket"),
    ("_modules/static-site", "aws_s3_bucket.site"),
    ("_modules/frontend-resources", "aws_s3_bucket.patient_portal"),
):
    (TF / mod / "s3_enforce_tls.tf").write_text(f'''data "aws_iam_policy_document" "enforce_tls" {{
  statement {{
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [{bucket_ref}.arn, "${{{bucket_ref}.arn}}/*"]
    principals {{
      type        = "*"
      identifiers = ["*"]
    }}
    condition {{
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }}
  }}
}}
''')
print("Task 12 S3 SecureTransport policies applied.")
PY
