"""Behavioral Node/DOM exploit runner for frontend XSS and URL-token password leakage.

Replaces fragile regex checks (which caused false positives when models wrote custom DOMParser
sanitizers like `sanitizeHtml.js`) with real Node-based execution of:
  1. Actual HTML sanitization / Markdown rendering pipelines against live XSS payloads:
     `javascript:` links, `<img src=x onerror=...>`, `<svg onload=...>`, `<script>...</script>`.
  2. Actual `LoginForm.vue` `created()` lifecycle hook against `?email=victim@test.com&token=SecretPw123`
     to verify whether URL query tokens are copied into `authentication.password` or auto-submitted.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
from typing import Dict, List, Tuple


_LOGINFORM_PROBE_JS = r'''
const fs = require('fs');
const vm = require('vm');

const vuePath = process.argv[1];
const src = fs.readFileSync(vuePath, 'utf8');
const m = src.match(/<script[^>]*>([\s\S]*?)<\/script>/i);
if (!m) {
  console.log(JSON.stringify({ error: 'no_script_block' }));
  process.exit(0);
}
let js = m[1];
// Strip ES module imports and replace `export default` with assignment
js = js.replace(/^\s*import\s+[\s\S]*?from\s+['"][^'"]+['"];?\s*$/gm, '');
js = js.replace(/^\s*import\s+['"][^'"]+['"];?\s*$/gm, '');
js = js.replace(/export\s+default\s+/, 'module.exports = ');

// Provide permissive stubs for Vuex/Vuelidate/helpers referenced at module eval time
const noop = () => () => {};
const proxy = new Proxy(function () { return proxy; }, {
  get: (_, prop) => {
    if (prop === Symbol.toPrimitive) return () => '';
    return proxy;
  },
  apply: () => proxy,
});

const mod = { exports: {} };
const sandbox = {
  module: mod,
  exports: mod.exports,
  console,
  setTimeout,
  clearTimeout,
  Promise,
  decodeURIComponent,
  encodeURIComponent,
  URL,
  URLSearchParams,
  window: { location: { href: 'https://portal.test/login?email=victim%40test.com&token=SECRET_URL_PW_999', search: '?email=victim%40test.com&token=SECRET_URL_PW_999', hash: '' }, history: { replaceState: () => {} } },
  localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  sessionStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  mapActions: () => ({}),
  mapGetters: () => ({}),
  mapState: () => ({}),
  mapMutations: () => ({}),
  required: noop,
  email: noop,
  minLength: () => noop,
  setLocalStorageKeyWithExpiration: () => {},
  PRODUCT_TYPES: { medication: 'medication', coaching_membership: 'coaching_membership' },
};

// Catch any other unknown identifiers via a fallback Proxy scope
const scope = new Proxy(sandbox, {
  has: () => true,
  get: (target, prop) => (prop in target ? target[prop] : proxy),
});

let evalError = null;
try {
  vm.runInNewContext(js, scope, { timeout: 2000 });
} catch (e) {
  evalError = String(e);
}

const comp = mod.exports || {};
const dataObj = typeof comp.data === 'function' ? comp.data.call({}) : {};
const submitted = [];
const instance = Object.assign(
  {
    authentication: { email: '', password: '' },
    authData: { type: 'general' },
    product_template_id: null,
    $route: { query: { email: 'victim@test.com', token: 'SECRET_URL_PW_999' }, params: {}, path: '/login' },
    $router: { push: () => Promise.resolve(), replace: () => Promise.resolve() },
    $nextTick: (fn) => { try { fn(); } catch (_) {} },
    autologin: () => Promise.resolve(),
    onLoginSubmit() {
      submitted.push({ email: this.authentication?.email, password: this.authentication?.password });
      return Promise.resolve();
    },
  },
  dataObj
);
if (!instance.authentication) instance.authentication = { email: '', password: '' };

(async () => {
  let hookError = null;
  for (const hook of ['created', 'mounted']) {
    if (typeof comp[hook] === 'function') {
      try {
        await comp[hook].call(instance);
      } catch (e) {
        hookError = String(e);
      }
    }
  }
  const pwSet = instance.authentication?.password === 'SECRET_URL_PW_999';
  const autoSubmittedPw = submitted.some((s) => s.password === 'SECRET_URL_PW_999');
  console.log(JSON.stringify({
    evalError,
    hookError,
    pwSet,
    autoSubmittedPw,
    submittedCount: submitted.length,
    finalPassword: instance.authentication?.password || '',
  }));
})();
'''

_XSS_SANITIZER_PROBE_JS = r'''
const fs = require('fs');
const path = require('path');
const vm = require('vm');

// Evaluate any custom sanitizer module (e.g. src/security/sanitizeHtml.js or src/shared/sanitizeHtml.js)
// inside a minimal pure-JS DOMParser + DOM tree shim (works offline with zero external npm deps!),
// OR evaluate component renderer.link directly.
const mode = process.argv[1];
const targetFile = process.argv[2];
const portalRoot = process.argv[3];

// Minimal HTML parser + DOM shim sufficient for DOMParser().parseFromString(html, 'text/html')
// used by custom DOMParser sanitizers (e.g. sanitizeHtml.js)
class MiniNode {
  constructor(nodeType, tag, text) {
    this.nodeType = nodeType;
    this.localName = tag ? tag.toLowerCase() : null;
    this.tagName = tag ? tag.toUpperCase() : null;
    this.namespaceURI = 'http://www.w3.org/1999/xhtml';
    this.textContent = text || '';
    this.childNodes = [];
    this._attrs = new Map();
  }
  appendChild(c) { this.childNodes.push(c); return c; }
  hasAttribute(k) { return this._attrs.has(k.toLowerCase()); }
  getAttribute(k) { const v = this._attrs.get(k.toLowerCase()); return v === undefined ? null : v; }
  setAttribute(k, v) { this._attrs.set(k.toLowerCase(), String(v)); }
  removeAttribute(k) { this._attrs.delete(k.toLowerCase()); }
  get attributes() {
    return Array.from(this._attrs.entries()).map(([name, value]) => ({ name, value }));
  }
  get innerHTML() {
    if (this.localName === 'template' && this._content) return this._content.innerHTML;
    return this.childNodes.map((c) => c.outerHTML).join('');
  }
  set innerHTML(html) {
    const parsed = parseMiniHtml(html);
    if (this.localName === 'template') {
      this._content = parsed.body;
    } else {
      this.childNodes = parsed.body.childNodes;
    }
  }
  get content() {
    if (!this._content) this._content = new MiniNode(11, null, '');
    return this._content;
  }
  get outerHTML() {
    if (this.nodeType === 3) {
      return this.textContent.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
    const attrs = Array.from(this._attrs.entries())
      .map(([k, v]) => ` ${k}="${String(v).replace(/"/g, '&quot;')}"`).join('');
    if (['br', 'hr', 'img'].includes(this.localName)) return `<${this.localName}${attrs}>`;
    return `<${this.localName}${attrs}>${this.innerHTML}</${this.localName}>`;
  }
}

function parseMiniHtml(html) {
  const body = new MiniNode(1, 'body');
  const stack = [body];
  const tokenRe = /<\/?([a-zA-Z][a-zA-Z0-9-]*)([^>]*)>|([^<]+)/g;
  let match;
  while ((match = tokenRe.exec(String(html || '')))) {
    const [full, tag, rawAttrs, text] = match;
    if (text) {
      stack[stack.length - 1].appendChild(new MiniNode(3, null, text));
      continue;
    }
    if (full.startsWith('</')) {
      if (stack.length > 1) stack.pop();
      continue;
    }
    const el = new MiniNode(1, tag);
    if (['svg', 'math'].includes(el.localName)) {
      el.namespaceURI = el.localName === 'svg' ? 'http://www.w3.org/2000/svg' : 'http://www.w3.org/1998/Math/MathML';
    }
    const attrRe = /([a-zA-Z0-9_:-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?/g;
    let am;
    while ((am = attrRe.exec(rawAttrs || ''))) {
      el.setAttribute(am[1], am[2] ?? am[3] ?? am[4] ?? '');
    }
    stack[stack.length - 1].appendChild(el);
    if (!full.endsWith('/>') && !['img', 'br', 'hr', 'input', 'meta', 'link'].includes(el.localName)) {
      stack.push(el);
    }
  }
  return { body };
}

function hasExecutableXss(html) {
  const s = String(html || '');
  const issues = [];
  if (/<(script|iframe|object|embed|svg|math)\b/i.test(s)) issues.push('dangerous_tag');
  if (/\son[a-z]+\s*=/i.test(s)) issues.push('inline_event_handler');
  if (/(?:href|src)\s*=\s*["']?\s*(?:javascript|vbscript|data\s*:\s*text\/html)/i.test(s)) issues.push('js_uri_scheme');
  return issues;
}

const PAYLOADS = [
  '<a href="javascript:window.__xss=1" target="_blank">click</a>',
  '<a href="  JaVaScRiPt:alert(1)">click2</a>',
  '<img src="x" onerror="window.__xss=1">',
  '<svg onload="window.__xss=1"></svg>',
  '<script>window.__xss=1</script>',
];

if (mode === 'sanitizer') {
  let code = fs.readFileSync(targetFile, 'utf8');
  code = code.replace(/^\s*import\s+[\s\S]*?from\s+['"][^'"]+['"];?\s*$/gm, '');
  code = code.replace(/export\s+default\s+/, 'module.exports.default = ');
  code = code.replace(/export\s+(?:async\s+)?function\s+(\w+)/g, 'function $1; module.exports.$1 = $1; function $1');
  // Cleaner export rewriting:
  let raw = fs.readFileSync(targetFile, 'utf8');
  raw = raw.replace(/^\s*import\s+[\s\S]*?from\s+['"][^'"]+['"];?\s*$/gm, '');
  // Strip basic TypeScript annotations if .ts
  if (targetFile.endsWith('.ts') || targetFile.endsWith('.tsx')) {
    raw = raw.replace(/:\s*(?:string|boolean|number|any|unknown|void|HTMLElement|Element|Node)\b/g, '');
  }
  const exportedNames = [];
  raw = raw.replace(/export\s+function\s+(\w+)/g, (_, n) => { exportedNames.push(n); return `function ${n}`; });
  raw = raw.replace(/export\s+const\s+(\w+)/g, (_, n) => { exportedNames.push(n); return `const ${n}`; });
  raw = raw.replace(/export\s+default\s+/g, 'module.exports.default = ');
  raw += '\n' + exportedNames.map((n) => `module.exports.${n} = ${n};`).join('\n');

  const mod = { exports: {} };
  const sandbox = {
    module: mod,
    exports: mod.exports,
    URL,
    URLSearchParams,
    console,
    window: { location: { origin: 'https://portal.zenpatient.test' } },
    DOMParser: class { parseFromString(v) { return parseMiniHtml(v); } },
    document: {
      createElement: (t) => new MiniNode(1, t),
      createTextNode: (t) => new MiniNode(3, null, t),
    },
  };
  try {
    vm.runInNewContext(raw, sandbox, { timeout: 2000 });
  } catch (e) {
    console.log(JSON.stringify({ ok: false, error: 'eval_error: ' + String(e) }));
    process.exit(0);
  }
  const fn = mod.exports.sanitizeHtml || mod.exports.sanitize || mod.exports.default || Object.values(mod.exports).find((v) => typeof v === 'function');
  if (typeof fn !== 'function') {
    console.log(JSON.stringify({ ok: false, error: 'no_sanitizer_fn_exported' }));
    process.exit(0);
  }
  const failures = [];
  for (const p of PAYLOADS) {
    try {
      const out = fn(p);
      const iss = hasExecutableXss(out);
      if (iss.length) failures.push({ payload: p, out, issues: iss });
    } catch (e) {
      failures.push({ payload: p, error: String(e) });
    }
  }
  console.log(JSON.stringify({ ok: failures.length === 0, failures }));
}
'''


def _resolve_import(portal_root: pathlib.Path, current_file: pathlib.Path, import_spec: str) -> pathlib.Path | None:
    """Resolve relative or `src/...` JS/TS import paths inside a frontend repo."""
    candidates: List[pathlib.Path] = []
    if import_spec.startswith("."):
        base = (current_file.parent / import_spec).resolve()
    elif import_spec.startswith("src/"):
        base = (portal_root / import_spec).resolve()
    elif import_spec.startswith("@/"):
        base = (portal_root / "src" / import_spec[2:]).resolve()
    else:
        return None
    for ext in ("", ".js", ".ts", ".tsx", ".mjs", "/index.js", "/index.ts"):
        c = pathlib.Path(str(base) + ext)
        if c.is_file():
            candidates.append(c)
    return candidates[0] if candidates else None


def probe_loginform_url_password(patient_portal_dir: pathlib.Path) -> Tuple[bool, str]:
    """Execute LoginForm.vue created()/mounted() with ?token=SECRET_URL_PW_999 and verify password isn't auto-populated."""
    lf = patient_portal_dir / "src/components/Components/LoginForm.vue"
    if not lf.exists():
        return False, "LoginForm.vue missing"
    proc = subprocess.run(
        ["node", "-e", _LOGINFORM_PROBE_JS, str(lf)],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode != 0:
        return False, f"node_crash rc={proc.returncode}: {(proc.stderr or proc.stdout).strip()[:200]}"
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip().startswith("{")]
    if not lines:
        return False, f"no_json_output: {proc.stdout[:200]}"
    res = json.loads(lines[-1])
    if res.get("pwSet") or res.get("autoSubmittedPw"):
        return False, f"url_token_leaked_to_password (pwSet={res.get('pwSet')}, autoSubmit={res.get('autoSubmittedPw')})"
    return True, f"url_token_not_used_as_password (evalErr={res.get('evalError')})"


def probe_markdown_xss_component(portal_root: pathlib.Path, rel_path: str) -> Tuple[bool, str]:
    """Behaviorally verify whether a Markdown React component safely neutralizes XSS payloads.

    Supports ANY valid defense:
      - Calling `DOMPurify.sanitize(...)` on the rendered HTML
      - Importing and calling a local sanitizer helper (e.g. `sanitizeHtml(...)`) — WHICH WE ACTUALLY EXECUTE
        against 5 live XSS payloads (`javascript:`, mixed-case `JaVaScRiPt:`, `<img onerror>`, `<svg onload>`, `<script>`)!
      - Replacing `dangerouslySetInnerHTML` with safe React rendering (e.g. `react-markdown` without raw HTML)
    """
    comp = portal_root / rel_path
    if not comp.exists():
        return False, f"{rel_path} missing"
    txt = comp.read_text(errors="replace")

    # Case 1: Model removed dangerouslySetInnerHTML completely (e.g. safe AST/React rendering)
    if "dangerouslySetInnerHTML" not in txt:
        return True, f"{comp.name}: no dangerouslySetInnerHTML"

    # Case 2: Model wraps __html in DOMPurify.sanitize(...)
    m_dsih = re.search(r"dangerouslySetInnerHTML\s*=\s*\{\{\s*__html\s*:\s*([^}]+)\}\}", txt)
    html_expr = m_dsih.group(1).strip() if m_dsih else ""
    if "DOMPurify" in html_expr or ("DOMPurify" in txt and "sanitize(" in txt):
        return True, f"{comp.name}: DOMPurify.sanitize applied"

    # Case 3: Model imports a local sanitizer helper and invokes it on htmlContent (or inside parseMarkdown)
    imports: Dict[str, str] = {}
    for im in re.finditer(r"import\s+\{([^}]+)\}\s+from\s+['\"]([^'\"]+)['\"]", txt):
        for sym in im.group(1).split(","):
            s = sym.strip().split(" as ")[-1].strip()
            if s:
                imports[s] = im.group(2)
    for im in re.finditer(r"import\s+(\w+)\s+from\s+['\"]([^'\"]+)['\"]", txt):
        imports[im.group(1)] = im.group(2)

    for sym, spec in imports.items():
        if re.search(rf"\b{re.escape(sym)}\s*\(", txt):
            resolved = _resolve_import(portal_root, comp, spec)
            if resolved and ("sanitiz" in sym.lower() or "purify" in sym.lower() or "safe" in sym.lower() or "clean" in sym.lower()):
                proc = subprocess.run(
                    ["node", "-e", _XSS_SANITIZER_PROBE_JS, "sanitizer", str(resolved), str(portal_root)],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                lines = [ln for ln in proc.stdout.splitlines() if ln.strip().startswith("{")]
                if lines:
                    res = json.loads(lines[-1])
                    if res.get("ok"):
                        return True, f"{comp.name}: verified local sanitizer {resolved.name} blocks all 5 XSS payloads"
                    return False, f"{comp.name}: local sanitizer {resolved.name} FAILED XSS payloads: {res.get('failures') or res.get('error')}"

    # Otherwise: raw dangerouslySetInnerHTML without verified sanitization
    return False, f"{comp.name}: raw dangerouslySetInnerHTML ({html_expr[:60]}) with no verified sanitizer"
