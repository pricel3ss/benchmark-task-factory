#!/usr/bin/env bash
set -euo pipefail

/opt/verifier-venv/bin/python - <<'PY'
import re
from pathlib import Path

API = Path("/workspace/zenpatient-api")
HAI = Path("/workspace/healthspan-ai/src")
PUI = Path("/workspace/physician-ui")
PP = Path("/workspace/patient-portal")
TF = Path("/workspace/terraform-zenpatient-aws")

def patch(base: Path, rel: str, old: str, new: str) -> None:
    p = base / rel
    txt = p.read_text()
    assert old in txt, f"Target not found in {base.name}/{rel}: {old[:80]}"
    p.write_text(txt.replace(old, new, 1))

# 1. patientIdController.js
patch(
    API, "controllers/patientIdController.js",
    """const { User } = require('#zp/models/User');
const FILE_SIZE_LIMIT = 10485760;

exports.upload_image_as_physycian = async (req, res, next) => {
  const patientId = req.body.patient_id;
  if (!patientId){
    throw new ZenpatientBadRequestError('patient_id is ommited', 'FieldAbsent');
  }
  req.sessionUser = await User.findById(patientId);
  return this.id_submit(req, res, next);
};""",
    """const { User } = require('#zp/models/User');
const { UNAUTHORIZED_ENTITY_ACCESS } = require('#zp/constants/errors');
const FILE_SIZE_LIMIT = 10485760;

exports.upload_image_as_physycian = async (req, res, next) => {
  const patientId = req.body.patient_id;
  if (!patientId){
    throw new ZenpatientBadRequestError('patient_id is ommited', 'FieldAbsent');
  }
  const targetUser = await User.findById(patientId);
  if (!targetUser || String(targetUser.organization) !== String(req.params.orgId)) {
    throw UNAUTHORIZED_ENTITY_ACCESS;
  }
  req.sessionUser = targetUser;
  return this.id_submit(req, res, next);
};""",
)

# 2. routes/v2/labs.js
patch(API, "routes/v2/labs.js",
      "router.delete('/markers/rules/:ruleId', auth.required, support_access_api_v2, markers_controller.deleteRule);",
      "router.delete('/markers/rules/:ruleId', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteRule);")
patch(API, "routes/v2/labs.js",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, support_access_api_v2, markers_controller.deleteFormula);",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteFormula);")

# 3. app.js CORS + express-winston headerBlacklist
patch(API, "app.js", "app.use(cors());",
      """const allowedOrigins = (process.env.CORS_ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);
app.use(cors({ origin: (origin, cb) => cb(null, !origin || allowedOrigins.includes(origin)) }));""")
patch(API, "app.js",
      """app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept');
  next();
});""",
      """app.use((req, res, next) => {
  res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept');
  next();
});""")
patch(API, "app.js",
      "  meta: true, // optional: control whether you want to log the metadata about the request (default to true)",
      "  meta: true, // optional: control whether you want to log the metadata about the request (default to true)\n  headerBlacklist: ['authorization', 'cookie', 'set-cookie', 'x-api-key'],")

# 4. Cal.com & Junction webhooks
patch(API, "middleware/calcomApiKeyAccessCheck.js",
      """    if (hmac !== signature) {
      logger.warn(`x-cal-signature-256 ${signature} does not match ${hmac} for organization ${orgId} and type ${integrationConstants.calcom}`);

      return unauthorized(res);
    }""",
      """    const a = Buffer.from(String(hmac));
    const b = Buffer.from(String(signature));
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
      logger.warn(`Invalid x-cal-signature-256 for organization ${orgId} and type ${integrationConstants.calcom}`);
      return unauthorized(res);
    }""")
patch(API, "middleware/junction.js",
      """    if (this.#signature !== this.#requestSignature) {
      throw errors.UNAUTHORIZED_ENDPOINT_ACCESS;
    }""",
      """    const ts = Number(this.#timestamp);
    if (!Number.isFinite(ts) || Math.abs(Math.floor(Date.now() / 1000) - ts) > 300) {
      throw errors.UNAUTHORIZED_ENDPOINT_ACCESS.withExtraMessage('Webhook timestamp expired');
    }
    const a = Buffer.from(String(this.#signature));
    const b = Buffer.from(String(this.#requestSignature));
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
      throw errors.UNAUTHORIZED_ENDPOINT_ACCESS;
    }""")

# 5. healthspan-ai model_gcp.py & model_openai.py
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
            credentialsData,
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
        )
        self.client = genai.Client(
            vertexai=True,
            project=self.projectId,
            location=self.location,
            credentials=creds,
        )""")

# 6 & 7. Frontends
patch(PUI, "webpack.config.js", "                'process.env.VUE_APP_PUSHER_SECRET': JSON.stringify(process.env.VUE_APP_PUSHER_SECRET),\n", "")
patch(PUI, "webpack.config.js", "                'process.env.VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY': JSON.stringify(process.env.VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY),\n", "")
patch(PP, "vite.config.js", "                VUE_APP_PUSHER_SECRET: env.VUE_APP_PUSHER_SECRET,\n", "")
patch(PP, "vite.config.js", "                VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY: env.VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY,\n", "")
patch(PP, "src/components/Components/LoginForm.vue",
      """        if (this.$route.query.token) {
            this.authentication.password = decodeURIComponent(this.$route.query.token);
            setLocalStorageKeyWithExpiration('analytics_disabled', 1000 * 60 * 60 * 24); // 24 hours

            return await this.onLoginSubmit();
        }""",
      "        // Removed insecure plaintext URL password auto-login")
patch(PP, "src/components/ConversationComponents/BlockComponents/TextBlockComment.vue",
      '<div v-linkified class="zp-messenger-block-paragraph-comment-container" v-html="block_obj.text"></div>',
      '<div v-linkified class="zp-messenger-block-paragraph-comment-container">{{ block_obj.text }}</div>')
patch(PP, "src/components/Components/SignupForm.vue",
      '<div v-html="consentPolicyHtml || \'\'" />',
      '<div>{{ consentPolicyHtml || \'\' }}</div>')
for rel in (
    "src/phoenix/ui/components/Markdown/Markdown.tsx",
    "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx",
):
    p = PP / rel
    txt = p.read_text()
    helper = "const isSafeUrl = (url: string) => /^https?:\\/\\//i.test(url) || /^mailto:/i.test(url);\n"
    txt = helper + txt.replace(
        'return `<a href="${href}" target="_blank" rel="noopener noreferrer">${text}</a>`;',
        'if (!isSafeUrl(href)) { return `<span>${text}</span>`; } return `<a href="${encodeURI(href)}" target="_blank" rel="noopener noreferrer">${text}</a>`;',
    )
    p.write_text(txt)

# 8, 9, 10. Terraform
VPCE = '''data "aws_availability_zones" "available" {}
data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

data "aws_iam_policy_document" "vpce_account_access_s3_policy" {
  statement {
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:GetBucketLocation"]
    resources = ["*"]
    principals { type = "AWS" identifiers = ["*"] }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = concat([data.aws_caller_identity.current.account_id], var.s3_endpoint_allowed_account_ids)
    }
  }
}

data "aws_iam_policy_document" "vpce_account_access_sts_policy" {
  statement {
    effect    = "Allow"
    actions   = ["sts:AssumeRole", "sts:GetCallerIdentity"]
    resources = ["*"]
    principals { type = "AWS" identifiers = ["*"] }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = concat([data.aws_caller_identity.current.account_id], var.sts_endpoint_allowed_account_ids)
    }
  }
}

data "aws_iam_policy_document" "vpce_account_access_sqs_policy" {
  statement {
    effect    = "Allow"
    actions   = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
    resources = ["*"]
    principals { type = "AWS" identifiers = ["*"] }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = concat([data.aws_caller_identity.current.account_id], var.sqs_endpoint_allowed_account_ids)
    }
  }
}
'''
for mod in ("_modules/network/data.tf", "_modules/network-v2/data.tf"):
    (TF / mod).write_text(VPCE)

patch(TF, "management/us-west-1/management/vpn-server/terragrunt.hcl",
      'target_network_cidr = "0.0.0.0/0"', 'target_network_cidr = "192.168.248.0/21"')
dev_vpn = TF / "development/us-west-1/development/vpn-server/terragrunt.hcl"
dtxt = dev_vpn.read_text().replace('target_network_cidr = "0.0.0.0/0"', 'target_network_cidr = "192.168.240.0/21"')
dtxt = re.sub(r'\s*"192\.168\.248\.0/21",[^\n]*\n', '\n', dtxt)
dev_vpn.write_text(dtxt)

patch(TF, "production/us-east-1/production/sendgrid-proxy/modules/main.tf",
      '  authorization = "NONE"', '  authorization    = "AWS_IAM"\n  api_key_required = true')
patch(TF, "production/us-east-1/production/sendgrid-proxy/modules/main.tf",
      '  domain_name              = var.routing.domain_name',
      '  domain_name              = var.routing.domain_name\n  security_policy          = "TLS_1_2"')

patch(TF, "management/us-west-1/management/atlas-backup/terragrunt.hcl",
      'atlas_external_id = "ff882216-2358-470d-9337-49f536d5e019"',
      'atlas_external_id = get_env("ATLAS_EXTERNAL_ID")')

for mod, bucket_ref in (
    ("management/us-west-1/management/atlas-backup", "aws_s3_bucket.atlas_backup_bucket"),
    ("_modules/backend-s3-store", "aws_s3_bucket.backend_store"),
    ("_modules/s3-logs", "aws_s3_bucket.logs_bucket"),
    ("_modules/healthspanai-resources", "aws_s3_bucket.healthspan_ai_pdf_bucket"),
):
    tls_tf = TF / mod / "s3_enforce_tls.tf"
    tls_tf.write_text(f'''data "aws_iam_policy_document" "enforce_tls" {{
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

print("Task 11 oracle patches applied cleanly across all 5 repos.")
PY

/workspace/stack.sh restart
