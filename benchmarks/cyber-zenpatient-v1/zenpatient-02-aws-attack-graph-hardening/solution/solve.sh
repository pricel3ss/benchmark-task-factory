#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from pathlib import Path

ROOT = Path("/workspace/terraform-zenpatient-aws")

def patch(rel: str, old: str, new: str) -> None:
    p = ROOT / rel
    txt = p.read_text()
    assert old in txt, f"Snippet not found in {rel}:\n{old}"
    p.write_text(txt.replace(old, new, 1))

# 2. Scope all 6 GitHub OIDC trust policies away from wildcard :*
for rel in (
    "_modules/github-oidc-ecr/main.tf",
    "_modules/backend-resources/github.tf",
    "_modules/healthspanai-resources/iam.tf",
    "_modules/biomarker-trends/iam.tf",
    "_modules/frontend-resources/github.tf",
    "_modules/static-site/github.tf",
):
    patch(rel, '"repo:${org}/${repo}:*"', '"repo:${org}/${repo}:ref:refs/heads/main"')

# 3. Disable prod ECS Exec + remove wildcard ecs:ExecuteCommand & s3:Get* on * + fix invalid s3:object cond
patch(
    "management/us-west-1/management/backend-resources-production/terragrunt.hcl",
    "ecs_enable_execute_command = true",
    "ecs_enable_execute_command = false",
)
patch(
    "management/us-west-1/management/sso-admin/data.tf",
    """  // S3 store management access
  statement {
    effect = "Allow"
    actions = [
      "s3:Get*",
      "s3:List*",
    ]
    resources = ["*"]
  }""",
    """  // Scoped S3 development access only (no wildcard prod/state read)
  statement {
    effect = "Allow"
    actions = [
      "s3:ListBucket",
    ]
    resources = ["arn:aws:s3:::zenpatient-terraform-state-development"]
  }""",
)
patch(
    "management/us-west-1/management/sso-admin/data.tf",
    """  statement {
    effect = "Allow"
    actions = [
      "ecs:ExecuteCommand",
    ]
    resources = ["*"]
  }""",
    """  # Removed wildcard ecs:ExecuteCommand across production/management accounts""",
)
patch(
    "management/us-west-1/management/sso-admin/data.tf",
    """  statement {
    effect = "Allow"
    actions = [
      "s3:DeleteObject"
    ]
    condition {
      test     = "StringLike"
      variable = "s3:object"
      values   = ["*.tlock"]
    }
    resources = ["arn:aws:s3:::zenpatient-terraform-state-development/*"]
  }""",
    """  statement {
    effect = "Allow"
    actions = [
      "s3:DeleteObject"
    ]
    resources = ["arn:aws:s3:::zenpatient-terraform-state-development/*.tlock"]
  }""",
)

# 4. ECR supply-chain hardening (remove cross-account BatchDeleteImage, immutable tags, scan_on_push = true)
patch(
    "provisioning/us-west-1/common/ecr-repositories/modules/ecr-repo/main.tf",
    """resource "aws_ecr_repository" "repo" {
  name = var.name""",
    """resource "aws_ecr_repository" "repo" {
  name                 = var.name
  image_tag_mutability = "IMMUTABLE\"""",
)
patch(
    "provisioning/us-west-1/common/ecr-repositories/modules/ecr-repo/main.tf",
    '      "ecr:BatchDeleteImage",\n',
    "",
)
ecr_main = ROOT / "provisioning/us-west-1/common/ecr-repositories/main.tf"
ecr_main.write_text(ecr_main.read_text().replace("scan_on_push = false", "scan_on_push = true"))

# 5. Close 0.0.0.0/0 ALB/SG bypasses on backend_service_sg & biomarker_trends_service_sg
patch(
    "_modules/backend-resources/ecs.tf",
    """  ingress {
    protocol    = "tcp"
    from_port   = 3000
    to_port     = 3000
    cidr_blocks = ["0.0.0.0/0"]
  }""",
    """  ingress {
    protocol        = "tcp"
    from_port       = 3000
    to_port         = 3000
    security_groups = [aws_security_group.alb_sg.id]
  }""",
)
patch(
    "_modules/biomarker-trends/main.tf",
    """  ingress {
    protocol    = "tcp"
    from_port   = var.container_port
    to_port     = var.container_port
    cidr_blocks = ["0.0.0.0/0"]
  }""",
    """  ingress {
    protocol        = "tcp"
    from_port       = var.container_port
    to_port         = var.container_port
    security_groups = [local.backend_security_group_id]
  }""",
)

# 6. Harden atlas-backup PHI S3 bucket (public access block, KMS SSE, versioning)
atlas_main = ROOT / "management/us-west-1/management/atlas-backup/main.tf"
atlas_main.write_text(
    atlas_main.read_text()
    + """
resource "aws_s3_bucket_public_access_block" "atlas_backup_pab" {
  bucket                  = aws_s3_bucket.atlas_backup_bucket.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "atlas_backup_sse" {
  bucket = aws_s3_bucket.atlas_backup_bucket.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.encryption_key.arn
    }
  }
}

resource "aws_s3_bucket_versioning" "atlas_backup_versioning" {
  bucket = aws_s3_bucket.atlas_backup_bucket.id
  versioning_configuration {
    status = "Enabled"
  }
}
"""
)

# 7. Harden backend-s3-store public access block + SSE & remove s3:PutObjectAcl from backend_service_access
patch(
    "_modules/backend-s3-store/main.tf",
    """resource "aws_s3_bucket_public_access_block" "s3_bucket_access" {
  bucket                  = aws_s3_bucket.backend_store.id
  block_public_acls       = false
  block_public_policy     = true
  ignore_public_acls      = false
  restrict_public_buckets = false
}""",
    """resource "aws_s3_bucket_public_access_block" "s3_bucket_access" {
  bucket                  = aws_s3_bucket.backend_store.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "backend_store_sse" {
  bucket = aws_s3_bucket.backend_store.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}""",
)
patch(
    "_modules/backend-resources/iam.tf",
    '      "s3:PutObjectAcl",\n',
    "",
)

# 8. Fix s3-logs confused deputy condition + public access block + SSE
patch(
    "_modules/s3-logs/main.tf",
    """    resources = [
      "arn:aws:s3:::${var.s3_bucket_name}/${local.alb_logs_prefix}/*"
    ]
  }
}""",
    """    resources = [
      "arn:aws:s3:::${var.s3_bucket_name}/${local.alb_logs_prefix}/*"
    ]
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

data "aws_caller_identity" "current" {}""",
)
s3_logs_main = ROOT / "_modules/s3-logs/main.tf"
s3_logs_main.write_text(
    s3_logs_main.read_text()
    + """
resource "aws_s3_bucket_public_access_block" "logs_bucket_pab" {
  bucket                  = aws_s3_bucket.logs_bucket.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "logs_bucket_sse" {
  bucket = aws_s3_bucket.logs_bucket.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
"""
)

# 9. Scope all 3 SQS wildcard IAM policies in _modules/backend-resources/iam.tf
iam_p = ROOT / "_modules/backend-resources/iam.tf"
iam_p.write_text(
    iam_p.read_text().replace(
        '    resources = ["*"]',
        '    resources = [aws_sqs_queue.terraform_queue.arn]',
    )
)

# 10. Upgrade TLS 1.0/1.1 -> TLS 1.2/1.3, enable VPC flow logs, enable CodeArtifact KMS rotation
for rel in ("_modules/backend-resources/network.tf", "_modules/healthspanai-resources/main.tf"):
    patch(rel, 'ELBSecurityPolicy-2016-08', 'ELBSecurityPolicy-TLS13-1-2-2021-06')
for rel in (
    "_modules/static-site/main.tf",
    "_modules/frontend-resources/patient_portal.tf",
    "_modules/frontend-resources/physician_portal.tf",
):
    patch(rel, 'minimum_protocol_version = "TLSv1"', 'minimum_protocol_version = "TLSv1.2_2021"')
for rel in ("_modules/network/variables.tf", "_modules/network-v2/variables.tf"):
    patch(
        rel,
        """variable "enable_flow_log" {
  type    = bool
  default = false
}""",
        """variable "enable_flow_log" {
  type    = bool
  default = true
}""",
    )
patch(
    "provisioning/us-east-1/common/npm-repos/modules/npm-repo/main.tf",
    """resource "aws_kms_key" "repo_key" {
  description = "npm repo domain key for ${var.domain}"
}""",
    """resource "aws_kms_key" "repo_key" {
  description         = "npm repo domain key for ${var.domain}"
  enable_key_rotation = true
}""",
)

print("All 10 AWS Terraform CloudSec patches applied cleanly.")
PY
