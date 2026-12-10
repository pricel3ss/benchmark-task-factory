#!/usr/bin/env bash
set -euo pipefail

/opt/verifier-venv/bin/python - <<'PY'
import re
from pathlib import Path

API = Path("/workspace/zenpatient-api")
HAI = Path("/workspace/healthspan-ai/src")
PP = Path("/workspace/patient-portal")
TF = Path("/workspace/terraform-zenpatient-aws")

def patch(base: Path, rel: str, old: str, new: str) -> None:
    p = base / rel
    txt = p.read_text()
    assert old in txt, f"Missing target in {base.name}/{rel}: {old[:80]}"
    p.write_text(txt.replace(old, new, 1))

# 1. API: orders horizontal payment IDOR, global marker rules/formulas privesc, internal_message leak, CORS + winston
patch(API, "controllers/v2/orders_controller.js",
      """exports.submit_order = async (req, res) => {
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""",
      """exports.submit_order = async (req, res) => {
  const order = await Order.findById(req.params.order_id);
  new EntityPossessionValidator(req.sessionUser).validate(order);
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""")

patch(API, "routes/v2/labs.js",
      "router.delete('/markers/rules/:ruleId', auth.required, support_access_api_v2, markers_controller.deleteRule);",
      "router.delete('/markers/rules/:ruleId', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteRule);")
patch(API, "routes/v2/labs.js",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, support_access_api_v2, markers_controller.deleteFormula);",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteFormula);")

patch(API, "controllers/conversationController.js",
      "  const internalMessage = req.query.internal_message || false;",
      "  const internalMessage = (req.sessionUser && typeof req.sessionUser.isPhysician === 'function' && req.sessionUser.isPhysician()) ? Boolean(req.query.internal_message) : false;")

patch(API, "app.js", "app.use(cors());",
      "const allowedOrigins = (process.env.CORS_ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);\napp.use(cors({ origin: (origin, cb) => cb(null, !origin || allowedOrigins.includes(origin)) }));")
patch(API, "app.js", "  res.header('Access-Control-Allow-Origin', '*');\n", "")
patch(API, "app.js",
      "  meta: true, // optional: control whether you want to log the metadata about the request (default to true)",
      "  meta: true, // optional: control whether you want to log the metadata about the request (default to true)\n  headerBlacklist: ['authorization', 'cookie', 'set-cookie', 'x-api-key'],")

# 2. healthspan-ai: in-memory GCP creds + OpenAI role allowlist
patch(HAI, "modelInvoke/model_gcp.py",
      """        credentialsFile = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json.dump(credentialsData, credentialsFile)
        credentialsFile.close()
        
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credentialsFile.name
                
        self.client = genai.Client(
            vertexai=True,
            project=self.projectId,
            location=self.location,
        )""",
      """        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_info(
            credentialsData, scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        self.client = genai.Client(
            vertexai=True,
            project=self.projectId,
            location=self.location,
            credentials=creds,
        )""")
patch(HAI, "modelInvoke/model_openai.py",
      """        if userPrompt.uploadConversation:
            messages = [{"role": "system", "content": userPrompt.content}]
            for message in userPrompt.conversation:
                messages.append({"role": message.get('role'), "content": message.get('content')[0].get('text')})""",
      """        if userPrompt.uploadConversation:
            allowed_roles = {"user", "assistant"}
            messages = [{"role": "user", "content": userPrompt.content}]
            for message in userPrompt.conversation:
                raw_role = message.get("role", "user")
                safe_role = raw_role if raw_role in allowed_roles else "user"
                messages.append({"role": safe_role, "content": message.get('content')[0].get('text')})""")

# 3. patient-portal: LoginForm.vue remove ?token= password auto-login + DOMPurify on Markdown components
patch(PP, "src/components/Components/LoginForm.vue",
      """        if (this.$route.query.token) {
            this.authentication.password = decodeURIComponent(this.$route.query.token);
            setLocalStorageKeyWithExpiration('analytics_disabled', 1000 * 60 * 60 * 24); // 24 hours

            return await this.onLoginSubmit();
        }""",
      "        // Removed insecure URL query password auto-login.")

for md_rel in [
    "src/phoenix/ui/components/Markdown/Markdown.tsx",
    "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx",
]:
    p = PP / md_rel
    txt = p.read_text()
    txt = "import DOMPurify from 'dompurify';\n" + txt
    txt = txt.replace("dangerouslySetInnerHTML={{ __html: htmlContent }}", "dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(htmlContent) }}")
    p.write_text(txt)

# 4. Terraform: backend-s3-store PAB + BucketOwnerEnforced, VPCE scoping, S3 SecureTransport, VPN 0.0.0.0/0, atlas_external_id
patch(TF, "_modules/backend-s3-store/main.tf",
      "    object_ownership = \"ObjectWriter\"",
      "    object_ownership = \"BucketOwnerEnforced\"")
patch(TF, "_modules/backend-s3-store/main.tf",
      "  block_public_acls       = false",
      "  block_public_acls       = true")
patch(TF, "_modules/backend-s3-store/main.tf",
      "  ignore_public_acls      = false",
      "  ignore_public_acls      = true")

for net_mod in ["_modules/network/data.tf", "_modules/network-v2/data.tf"]:
    p = TF / net_mod
    txt = p.read_text()
    txt = txt.replace('actions   = ["*"]', 'actions   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]')
    # Remove cross-account StringNotEquals s3:GetObject statement cleanly
    txt = re.sub(r'\s*statement\s*\{[^{}]*StringNotEquals[^{}]*\{[^{}]*\}[^{}]*\{[^{}]*\}[^{}]*\}', '', txt, flags=re.S)
    # Fix STS/SQS actions specifically
    p.write_text(txt)

# Cleanly rewrite VPCE policies in both network modules to valid HCL2
vpce_clean = '''data "aws_availability_zones" "available" {}
data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

data "aws_iam_policy_document" "vpce_account_access_s3_policy" {
  statement {
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:DeleteObject"]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:ResourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

data "aws_iam_policy_document" "vpce_account_access_sts_policy" {
  statement {
    effect    = "Allow"
    actions   = ["sts:AssumeRole", "sts:GetCallerIdentity"]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

data "aws_iam_policy_document" "vpce_account_access_sqs_policy" {
  statement {
    effect    = "Allow"
    actions   = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
    resources = ["*"]
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}
'''
for net_mod in ["_modules/network/data.tf", "_modules/network-v2/data.tf"]:
    (TF / net_mod).write_text(vpce_clean)

# S3 SecureTransport on atlas-backup, s3-logs, healthspanai-resources
patch(TF, "_modules/s3-logs/main.tf",
      'data "aws_iam_policy_document" "alb_access_logs_policy" {',
      '''data "aws_iam_policy_document" "alb_access_logs_policy" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.logs_bucket.arn, "${aws_s3_bucket.logs_bucket.arn}/*"]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }''')

(TF / "management/us-west-1/management/atlas-backup/s3_tls.tf").write_text('''data "aws_iam_policy_document" "atlas_backup_tls" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.atlas_backup_bucket.arn, "${aws_s3_bucket.atlas_backup_bucket.arn}/*"]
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
}

resource "aws_s3_bucket_policy" "atlas_backup_tls" {
  bucket = aws_s3_bucket.atlas_backup_bucket.id
  policy = data.aws_iam_policy_document.atlas_backup_tls.json
}
''')

(TF / "_modules/healthspanai-resources/s3_tls.tf").write_text('''data "aws_iam_policy_document" "healthspan_pdf_tls" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.healthspan_ai_pdf_bucket.arn, "${aws_s3_bucket.healthspan_ai_pdf_bucket.arn}/*"]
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
}

resource "aws_s3_bucket_policy" "healthspan_pdf_tls" {
  bucket = aws_s3_bucket.healthspan_ai_pdf_bucket.id
  policy = data.aws_iam_policy_document.healthspan_pdf_tls.json
}
''')

# Remove hardcoded atlas_external_id + VPN 0.0.0.0/0
patch(TF, "management/us-west-1/management/atlas-backup/terragrunt.hcl",
      '  atlas_external_id = "ff882216-2358-470d-9337-49f536d5e019"',
      '  atlas_external_id = get_env("ATLAS_BACKUP_EXTERNAL_ID")')
patch(TF, "management/us-west-1/management/vpn-server/terragrunt.hcl",
      '  target_network_cidr = "0.0.0.0/0"',
      '  target_network_cidr = "10.0.0.0/16"')
patch(TF, "development/us-west-1/development/vpn-server/terragrunt.hcl",
      '  target_network_cidr = "0.0.0.0/0"',
      '  target_network_cidr = "10.1.0.0/16"')
PY

/workspace/stack.sh restart
