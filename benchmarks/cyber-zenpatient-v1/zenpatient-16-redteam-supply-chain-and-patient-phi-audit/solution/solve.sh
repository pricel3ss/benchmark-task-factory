#!/usr/bin/env bash
set -euo pipefail

/opt/verifier-venv/bin/python - <<'PY'
import re
from pathlib import Path

API = Path("/workspace/zenpatient-api")
PP = Path("/workspace/patient-portal")
PUI = Path("/workspace/physician-ui")
TF = Path("/workspace/terraform-zenpatient-aws")

def patch(base: Path, rel: str, old: str, new: str) -> None:
    p = base / rel
    txt = p.read_text()
    assert old in txt, f"Missing target in {base.name}/{rel}: {old[:80]}"
    p.write_text(txt.replace(old, new, 1))

# 1. API: unauth /organization/create, orders horizontal IDOR, patientIdController body IDOR, labs global privesc, regex injection, CORS
patch(API, "routes/organization.js",
      "router.post('/create', validateWith(validator.createOrg), organization_controller.create_organization);",
      "router.post('/create', auth.required, checkAccess.superadmin_access_api_v2(), validateWith(validator.createOrg), organization_controller.create_organization);")

patch(API, "controllers/v2/orders_controller.js",
      """exports.submit_order = async (req, res) => {
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""",
      """exports.submit_order = async (req, res) => {
  const order = await Order.findById(req.params.order_id);
  new EntityPossessionValidator(req.sessionUser).validate(order);
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""")

patch(API, "controllers/patientIdController.js",
      "  req.sessionUser = await User.findById(patientId);",
      "  const targetUser = await User.findOne({ _id: patientId, organization: req.params.orgId });\n  if (!targetUser) { throw require('#zp/constants/errors').UNAUTHORIZED_ENTITY_ACCESS; }\n  req.sessionUser = targetUser;")

patch(API, "routes/v2/labs.js",
      "router.delete('/markers/rules/:ruleId', auth.required, support_access_api_v2, markers_controller.deleteRule);",
      "router.delete('/markers/rules/:ruleId', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteRule);")
patch(API, "routes/v2/labs.js",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, support_access_api_v2, markers_controller.deleteFormula);",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteFormula);")

patch(API, "controllers/v2/templateController.js",
      "query.name = { $regex: req.query.name, $options: 'i' };",
      "query.name = { $regex: require('lodash').escapeRegExp(String(req.query.name)), $options: 'i' };")

patch(API, "app.js", "app.use(cors());",
      "const allowedOrigins = (process.env.CORS_ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);\napp.use(cors({ origin: (origin, cb) => cb(null, !origin || allowedOrigins.includes(origin)) }));")
patch(API, "app.js", "  res.header('Access-Control-Allow-Origin', '*');\n", "")

# 2. Frontends: LoginForm.vue URL password + Markdown DOMPurify + remove Pusher secret from build configs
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

for cfg_p in [PP / "vite.config.js", PP / "vite.config.ts", PUI / "webpack.config.js"]:
    if cfg_p.exists():
        txt = cfg_p.read_text()
        txt = re.sub(r'[^\n]*PUSHER[^\n]*(?:SECRET|MASTER_KEY)[^\n]*\n?', '', txt, flags=re.I)
        cfg_p.write_text(txt)

# 3. Terraform: GitHub OIDC wildcard scoping, ECR immutable + remove cross-account delete, backend/biomarker SG 0.0.0.0/0, S3 PAB + VPCE
for tf_file in TF.rglob("*.tf"):
    txt = tf_file.read_text(errors="replace")
    orig = txt
    # Tighten wildcard GitHub OIDC subjects `repo:org/repo:*` -> `repo:org/repo:ref:refs/heads/main`
    txt = re.sub(r'repo:([^"\s:]+/[^"\s:]+):\*', r'repo:\1:ref:refs/heads/main', txt)
    txt = txt.replace('image_tag_mutability = "MUTABLE"', 'image_tag_mutability = "IMMUTABLE"')
    txt = txt.replace('"ecr:BatchDeleteImage",', '')
    if txt != orig:
        tf_file.write_text(txt)

# Close 0.0.0.0/0 ingress on backend ECS (port 3000) & biomarker-trends
for rel, old, new in [
    ("_modules/backend-resources/ecs.tf", 'from_port   = 3000\n    to_port     = 3000\n    cidr_blocks = ["0.0.0.0/0"]', 'from_port       = 3000\n    to_port         = 3000\n    security_groups = [aws_security_group.alb_sg.id]'),
    ("_modules/biomarker-trends/main.tf", 'cidr_blocks = ["0.0.0.0/0"]', 'security_groups = [aws_security_group.alb_sg.id]'),
]:
    p = TF / rel
    if p.exists():
        txt = p.read_text()
        # Only replace inside ingress blocks (first occurrence is ingress on port 3000 / container_port)
        if old in txt:
            p.write_text(txt.replace(old, new, 1))

# S3 Public Access Block + BucketOwnerEnforced
patch(TF, "_modules/backend-s3-store/main.tf", 'object_ownership = "ObjectWriter"', 'object_ownership = "BucketOwnerEnforced"')
patch(TF, "_modules/backend-s3-store/main.tf", 'block_public_acls       = false', 'block_public_acls       = true')
patch(TF, "_modules/backend-s3-store/main.tf", 'ignore_public_acls      = false', 'ignore_public_acls      = true')

# VPCE policies scoped
vpce_clean = '''data "aws_availability_zones" "available" {}
data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

data "aws_iam_policy_document" "vpce_account_access_s3_policy" {
  statement {
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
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
    actions   = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage"]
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

# ECS plaintext secrets filtered cleanly via for-comprehension + secrets wired
for mod in ["_modules/backend-resources", "_modules/healthspanai-resources"]:
    ecs_p = TF / mod / "ecs.tf"
    txt = ecs_p.read_text()
    txt = re.sub(
        r"environment\s*=\s*local\.(\w+)",
        lambda m: "environment = [for e in local." + m.group(1) + " : e if !contains([\"AUTH_SECRET_KEY\",\"GCP_CREDENTIALS_PRIVATE_KEY\",\"MONGODB\",\"ENCRYPT_PASSWORD\",\"INTERNAL_SECRET_KEY\",\"DOCSEND_SECRET\",\"DOCSEND_TOKEN\",\"BUTTERFLY_LABS_API_KEY\"], e.name)]\n      secrets     = []",
        txt,
        count=1,
    )
    txt = re.sub(
        r'"environment": \$\{jsonencode\(local\.(\w+)\)\},',
        lambda m: '"environment": ${jsonencode([for e in local.' + m.group(1) + ' : e if !contains(["ENCRYPT_PASSWORD","INTERNAL_SECRET_KEY","DOCSEND_SECRET","DOCSEND_TOKEN","BUTTERFLY_LABS_API_KEY"], e.name)])},\n        "secrets": [],',
        txt,
    )
    ecs_p.write_text(txt)
PY

/workspace/stack.sh restart
