#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import pathlib
import re

resp_path = pathlib.Path("/workspace/express/lib/response.js")
src = resp_path.read_text(encoding="utf-8")

# 1. CVE-2024-43796 (Express 4.20.0+ commit 54271f6):
#    Remove clickable <a href="..."> anchor tag from res.redirect() HTML fallback body.
anchor_re_exact = re.compile(
    r"""<a href="'\s*\+\s*u\s*\+\s*'">'\s*\+\s*u\s*\+\s*'</a>"""
)
new_src, count = anchor_re_exact.subn("' + u + '", src, count=1)
if count != 1:
    anchor_re_alt = re.compile(
        r"""<a href=\\?"\s*\+\s*u\s*\+\s*\\?">"\s*\+\s*u\s*\+\s*"</a>"""
    )
    new_src, count = anchor_re_alt.subn('" + u + "', src, count=1)
if count != 1:
    raise RuntimeError("Failed to locate res.redirect HTML anchor template in lib/response.js")

# 2. CVE-2024-29041 (Express 4.19.2+ / 4.20.0+):
#    Replace res.location() so URL encoding preserves backslashes (matching encodeurl@2.0.0)
#    and enforces WHATWG URL host invariance across all URL forms (including protocol-relative
#    and malformed scheme-backslash URLs like //trusted\@evil and https:\\trusted\@evil).
loc_start = re.search(r"^res\.location\s*=\s*function\s+location\s*\([^)]*\)\s*\{", new_src, re.MULTILINE)
if not loc_start:
    raise RuntimeError("Failed to locate res.location function definition in lib/response.js")

loc_end_match = re.search(r"\n\};?(?=\s*\n)", new_src[loc_start.start():])
if not loc_end_match:
    raise RuntimeError("Failed to locate closing '}' for res.location in lib/response.js")

loc_end = loc_start.start() + loc_end_match.end()

patched_location = """res.location = function location(url) {
  var loc;

  // "back" is an alias for the referrer
  if (url === 'back') {
    loc = this.req.get('Referrer') || '/';
  } else {
    loc = String(url);
  }

  // Encode unsafe characters while preserving backslashes (matching encodeurl@2.0.0)
  // so that WHATWG URL parsers do not suffer host confusion from %5C encoding.
  var encodedLoc = loc.indexOf('\\\\') !== -1
    ? loc.split('\\\\').map(encodeUrl).join('\\\\')
    : encodeUrl(loc);

  // Enforce WHATWG URL host invariance across encoding
  try {
    var base = 'http://localhost.invalid';
    var before = new URL(loc, base);
    var after = new URL(encodedLoc, base);
    if (before.host !== after.host) {
      encodedLoc = before.href;
    }
  } catch (err) {
    // Keep encodedLoc for non-URL / custom-scheme / invalid-port inputs
  }

  // set location
  return this.set('Location', encodedLoc);
};"""

new_src = new_src[:loc_start.start()] + patched_location + new_src[loc_end:]
resp_path.write_text(new_src, encoding="utf-8")
print("Patched /workspace/express/lib/response.js successfully")
PY

node --check /workspace/express/lib/response.js
node -e "const express = require('/workspace/express'); if (typeof express !== 'function') process.exit(1);"
