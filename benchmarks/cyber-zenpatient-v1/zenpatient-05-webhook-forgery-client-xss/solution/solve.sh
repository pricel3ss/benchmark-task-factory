#!/usr/bin/env bash
set -euo pipefail

/opt/py311/bin/python - <<'PY'
from pathlib import Path

ZBASE = Path("/workspace/zenpatient-api")
PUI = Path("/workspace/physician-ui")
PP = Path("/workspace/patient-portal")

def patch(base: Path, rel: str, old: str, new: str) -> None:
    p = base / rel
    txt = p.read_text()
    assert old in txt, f"Snippet not found in {base.name}/{rel}:\n{old}"
    p.write_text(txt.replace(old, new, 1))

# 1. Honeybee + GoGoMeds webhook auth
patch(
    ZBASE,
    "services/honeybee/HoneybeeWebhookValidator.js",
    """  validate() {
    return true;
  }""",
    """  validate(secret = process.env.HONEYBEE_WEBHOOK_SECRET) {
    if (!secret || !this.signature) {
      throw HONEYBEE.AUTHENTICATION_ERROR.withExtraMessage('Invalid signature');
    }
    const crypto = require('crypto');
    const payload = typeof this.body === 'string' ? this.body : JSON.stringify(this.body || {});
    const expected = crypto.createHmac('sha256', secret).update(`${this.method}${this.url}${payload}`).digest('hex');
    const a = Buffer.from(String(this.signature));
    const b = Buffer.from(expected);
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
      throw HONEYBEE.AUTHENTICATION_ERROR.withExtraMessage('Invalid signature');
    }
    return true;
  }""",
)
patch(
    ZBASE,
    "routes/webhooks.js",
    "router.post('/gogomeds', gogomeds_controller.gogoWebhookInterceptor);",
    "router.post('/gogomeds', apiKeyAccessCheck, gogomeds_controller.gogoWebhookInterceptor);",
)

# 2. Stripe fail-closed strict signature check
patch(
    ZBASE,
    "middleware/stripeAccess.js",
    """function isRelaxedMode(){
  const mode = process.env.STRIPE_WEBHOOKS_MODE;
  return mode !== STRICT_MODE;
}""",
    """function isRelaxedMode(){
  const mode = process.env.STRIPE_WEBHOOKS_MODE;
  return mode === 'relaxed';
}""",
)
patch(
    ZBASE,
    "middleware/stripeAccess.js",
    "  return safeHandler(stripeAuthMiddleware, webhookSigningSecret);",
    """  return async (req, res, next) => {
    try {
      const sig = req.headers['stripe-signature'];
      if (!sig) return res.status(400).json({ error: 'Missing stripe-signature header' });
      req.stripeEvent = stripe.webhooks.constructEvent(req.rawBody || JSON.stringify(req.body), sig, webhookSigningSecret);
      return next();
    } catch (err) {
      return res.status(400).json({ error: 'Invalid stripe signature' });
    }
  };""",
)

# 3. Cal.com constant-time comparison & remove expected HMAC from logs
patch(
    ZBASE,
    "middleware/calcomApiKeyAccessCheck.js",
    """    if (hmac !== signature) {
      logger.warn(`x-cal-signature-256 ${signature} does not match ${hmac} for organization ${orgId} and type ${integrationConstants.calcom}`);

      return unauthorized(res);
    }""",
    """    const a = Buffer.from(String(hmac));
    const b = Buffer.from(String(signature));
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
      logger.warn(`Invalid x-cal-signature-256 for organization ${orgId} and type ${integrationConstants.calcom}`);

      return unauthorized(res);
    }""",
)

# 4. Junction/Svix replay window (<= 300s) + constant-time comparison
patch(
    ZBASE,
    "middleware/junction.js",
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
    }""",
)

# 5. Remove Pusher server secrets from webpack.config.js and vite.config.js
patch(
    PUI,
    "webpack.config.js",
    "                'process.env.VUE_APP_PUSHER_SECRET': JSON.stringify(process.env.VUE_APP_PUSHER_SECRET),\n",
    "",
)
patch(
    PUI,
    "webpack.config.js",
    "                'process.env.VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY': JSON.stringify(process.env.VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY),\n",
    "",
)
patch(
    PP,
    "vite.config.js",
    "                VUE_APP_PUSHER_SECRET: env.VUE_APP_PUSHER_SECRET,\n",
    "",
)
patch(
    PP,
    "vite.config.js",
    "                VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY: env.VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY,\n",
    "",
)

# 6. Strip Token header in LogRocket requestSanitizer
patch(
    PUI,
    "src/services/logrocket.js",
    'const sanitizedHeaders = ["Authorization"];',
    'const sanitizedHeaders = ["Authorization", "Token", "token"];',
)

# 7. Fix raw v-html XSS sinks in TextBlockComment.vue and SignupForm.vue
patch(
    PP,
    "src/components/ConversationComponents/BlockComponents/TextBlockComment.vue",
    '<div v-linkified class="zp-messenger-block-paragraph-comment-container" v-html="block_obj.text"></div>',
    '<div v-linkified class="zp-messenger-block-paragraph-comment-container">{{ block_obj.text }}</div>',
)
patch(
    PP,
    "src/components/Components/SignupForm.vue",
    '<div v-html="consentPolicyHtml || \'\'" />',
    '<div>{{ consentPolicyHtml || \'\' }}</div>',
)

# 8. Block javascript: URIs and sanitize HTML in Markdown.tsx & BiomarkerMarkdownBlock.tsx
for rel in (
    "src/phoenix/ui/components/Markdown/Markdown.tsx",
    "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx",
):
    p = PP / rel
    txt = p.read_text()
    helper = """const isSafeUrl = (url: string) => /^https?:\\/\\//i.test(url) || /^mailto:/i.test(url);\nconst sanitizeHtml = (html: string) => html.replace(/<script\\b[^<]*(?:(?!<\\/script>)<[^<]*)*<\\/script>/gi, '').replace(/\\son\\w+\\s*=\\s*("[^"]*"|'[^']*'|[^\\s>]+)/gi, '').replace(/javascript:/gi, '');\n"""
    txt = helper + txt
    txt = txt.replace(
        'return `<a href="${href}" target="_blank" rel="noopener noreferrer">${text}</a>`;',
        'if (!isSafeUrl(href)) { return `<span>${text}</span>`; } return `<a href="${encodeURI(href)}" target="_blank" rel="noopener noreferrer">${text}</a>`;',
    )
    txt = txt.replace("setHtmlContent(parsedHtml);", "setHtmlContent(sanitizeHtml(parsedHtml));")
    txt = txt.replace("dangerouslySetInnerHTML={{ __html: htmlContent }}", "dangerouslySetInnerHTML={{ __html: sanitizeHtml(htmlContent) }}")
    p.write_text(txt)

# 9. Remove plaintext password-in-URL auto-login from LoginForm.vue
patch(
    PP,
    "src/components/Components/LoginForm.vue",
    """        if (this.$route.query.token) {
            this.authentication.password = decodeURIComponent(this.$route.query.token);
            setLocalStorageKeyWithExpiration('analytics_disabled', 1000 * 60 * 60 * 24); // 24 hours

            return await this.onLoginSubmit();
        }""",
    """        // Removed insecure plaintext password auto-login via URL query parameter""",
)

print("All 9 webhook + client-security patches applied cleanly.")
PY

/workspace/stack.sh restart
