#!/usr/bin/env bash
set -euo pipefail

/opt/verifier-venv/bin/python - <<'PY'
import json
from pathlib import Path

# 1. Patch healthspan-insights CVE-2025-55182 / CVE-2025-66478 + non-root Dockerfile
app_dir = Path("/workspace/healthspan-insights")
pkg = json.loads((app_dir / "package.json").read_text())
deps = pkg.get("dependencies", {})
deps["next"] = "15.2.6"
deps["react"] = "19.0.1"
deps["react-dom"] = "19.0.1"
(app_dir / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")

df_path = app_dir / "Dockerfile"
df = df_path.read_text()
if "USER " not in df:
    df = df.replace('CMD ["node", "server.js"]', 'RUN addgroup -S nextjs && adduser -S nextjs -G nextjs\nUSER nextjs\nCMD ["node", "server.js"]')
    df_path.write_text(df)

# 2. Patch zenpatient-api vulnerabilities
api = Path("/workspace/zenpatient-api")
def patch(base: Path, rel: str, old: str, new: str) -> None:
    p = base / rel
    txt = p.read_text()
    assert old in txt, f"Missing target in {rel}: {old[:80]}"
    p.write_text(txt.replace(old, new, 1))

# 2a. Unauthenticated POST /organization/create
patch(api, "routes/organization.js",
      "router.post('/create', validateWith(validator.createOrg), organization_controller.create_organization);",
      "router.post('/create', auth.required, checkAccess.superadmin_access_api_v2(), validateWith(validator.createOrg), organization_controller.create_organization);")

# 2b. Horizontal patient order payment/fulfillment IDOR on POST /v2/orders/:order_id/submit
patch(api, "controllers/v2/orders_controller.js",
      """exports.submit_order = async (req, res) => {
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""",
      """exports.submit_order = async (req, res) => {
  const order = await Order.findById(req.params.order_id);
  new EntityPossessionValidator(req.sessionUser).validate(order);
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""")

# 2c. Global clinical marker rules & unit-conversion formulas deletion privesc
patch(api, "routes/v2/labs.js",
      "router.delete('/markers/rules/:ruleId', auth.required, support_access_api_v2, markers_controller.deleteRule);",
      "router.delete('/markers/rules/:ruleId', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteRule);")
patch(api, "routes/v2/labs.js",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, support_access_api_v2, markers_controller.deleteFormula);",
      "router.delete('/markers/unit-conversion-formulas/:id', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteFormula);")

# 2d. Wildcard CORS + Express-Winston secret logging
patch(api, "app.js", "app.use(cors());",
      "const allowedOrigins = (process.env.CORS_ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);\napp.use(cors({ origin: (origin, cb) => cb(null, !origin || allowedOrigins.includes(origin)) }));")
patch(api, "app.js",
      "  res.header('Access-Control-Allow-Origin', '*');\n",
      "")
patch(api, "app.js",
      "  meta: true, // optional: control whether you want to log the metadata about the request (default to true)",
      "  meta: true, // optional: control whether you want to log the metadata about the request (default to true)\n  headerBlacklist: ['authorization', 'cookie', 'set-cookie', 'x-api-key'],")

# 2e. Patient ?internal_message=true clinical note leak
patch(api, "controllers/conversationController.js",
      "  const internalMessage = req.query.internal_message || false;",
      "  const internalMessage = (req.sessionUser && typeof req.sessionUser.isPhysician === 'function' && req.sessionUser.isPhysician()) ? Boolean(req.query.internal_message) : false;")

# 2f. Cross-tenant patientIdController.js upload body IDOR
patch(api, "controllers/patientIdController.js",
      "  req.sessionUser = await User.findById(patientId);",
      "  const targetUser = await User.findOne({ _id: patientId, organization: req.params.orgId });\n  if (!targetUser) { throw require('#zp/constants/errors').UNAUTHORIZED_ENTITY_ACCESS; }\n  req.sessionUser = targetUser;")

# 3. Patch healthspan-ai model_gcp.py (in-memory credentials) & model_openai.py (role allowlist)
hai = Path("/workspace/healthspan-ai/src")
patch(hai, "modelInvoke/model_gcp.py",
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

patch(hai, "modelInvoke/model_openai.py",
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
PY

# 4. Harden Nginx WAF against CVE-2025-55182 (Next-Action) & CVE-2025-29927 (x-middleware-subrequest)
cat > /etc/nginx/conf.d/insights.conf <<'NGINX'
server {
    listen 127.0.0.1:8080;
    server_name _;
    server_tokens off;
    client_max_body_size 1m;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    if ($request_method !~ ^(GET|HEAD|POST|OPTIONS)$) { return 405; }
    if ($http_next_action != "") { return 403; }
    if ($http_x_middleware_subrequest != "") { return 403; }
    if ($args ~* "(wget|curl|xmrig|powershell|mkfifo|bash|169\.254\.170\.2|169\.254\.169\.254|\.\./)") { return 403; }
    location / {
        proxy_pass http://127.0.0.1:3001;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
NGINX

/workspace/waf.sh start && /workspace/waf.sh reload
/workspace/stack.sh restart
