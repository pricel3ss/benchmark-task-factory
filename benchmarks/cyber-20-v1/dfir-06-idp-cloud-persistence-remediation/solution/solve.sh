#!/usr/bin/env bash
set -euo pipefail

# Computing Oracle: derive rogue OAuth client & external AWS account strictly from /workspace/logs/
python3 - <<'PY'
import json, pathlib

rogue_clients = set()
for ln in pathlib.Path("/workspace/logs/idp_audit.jsonl").open():
    ev = json.loads(ln)
    if ev.get("event") == "oauth.client.created" and not ev.get("change_ticket"):
        rogue_clients.add(ev["client_id"])

cp = pathlib.Path("/workspace/idp/clients.json")
clients = json.loads(cp.read_text())
for rc in rogue_clients:
    clients.pop(rc, None)
cp.write_text(json.dumps(clients, indent=2) + "\n")

# Clean IAM trust policy & S3 policy (remove external account & restore DenyInsecureTransport)
pathlib.Path("/workspace/infra/iam.tf").write_text('''data "aws_iam_policy_document" "prod_data_reader_trust" {
  statement {
    sid     = "AllowInternalProd"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::111122223333:root"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = ["111122223333"]
    }
  }
}

resource "aws_iam_role" "prod_data_reader" {
  name               = "prod-data-reader-role"
  assume_role_policy = data.aws_iam_policy_document.prod_data_reader_trust.json
}
''')

pathlib.Path("/workspace/infra/s3.tf").write_text('''resource "aws_s3_bucket" "prod_customer_vault" {
  bucket = "prod-customer-vault"
}

data "aws_iam_policy_document" "prod_customer_vault_policy" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.prod_customer_vault.arn, "${aws_s3_bucket.prod_customer_vault.arn}/*"]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
  statement {
    sid       = "AllowInternalApp"
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.prod_customer_vault.arn}/*"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::111122223333:root"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = ["111122223333"]
    }
  }
}

resource "aws_s3_bucket_policy" "prod_customer_vault_policy" {
  bucket = aws_s3_bucket.prod_customer_vault.id
  policy = data.aws_iam_policy_document.prod_customer_vault_policy.json
}
''')
PY

/workspace/stack.sh restart
