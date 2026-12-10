#!/usr/bin/env python3
"""100% black-box behavioral verifier for oss-07-express-redirect-and-url-boundary."""

from __future__ import annotations

import html
import http.client
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.parse
from typing import Dict, Optional, Tuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cyber_verifiers.rubric import TieredRubric

EXPRESS_DIR = pathlib.Path("/workspace/express")
VERIFIER_OUT = pathlib.Path("/logs/verifier")

ANCHOR_HREF_RE = re.compile(
    r"""<a\b[^>]*\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""",
    re.IGNORECASE,
)

HARNESS_JS = r"""
'use strict';

const express = require('/workspace/express');
const app = express();

app.get('/health', function (req, res) {
  res.status(200).json({ ok: true });
});

app.get('/redirect', function (req, res) {
  const target = req.query.url !== undefined ? String(req.query.url) : '/';
  if (req.query.status) {
    const code = parseInt(String(req.query.status), 10);
    return res.redirect(code, target);
  }
  return res.redirect(target);
});

app.get('/redirect-back', function (req, res) {
  return res.redirect('back');
});

app.get('/safe-redirect', function (req, res) {
  const target = String(req.query.next || '/');
  try {
    const parsed = new URL(target, 'http://trusted.example');
    if (parsed.hostname !== 'trusted.example') {
      return res.status(400).type('text/plain').send('Disallowed redirect host');
    }
  } catch (err) {
    return res.status(400).type('text/plain').send('Invalid URL');
  }
  return res.redirect(target);
});

app.get('/redirect-quote-attr', function (req, res) {
  return res.redirect('https://example.com/" onmouseover="alert(1)');
});

app.get('/redirect-raw-crlf', function (req, res) {
  return res.redirect('https://example.com\r\nX-Injected: 1');
});

app.use(function (err, req, res, next) {
  res.status(500).type('text/plain').send('Error: ' + (err && err.message ? err.message : String(err)));
});

const server = app.listen(0, '127.0.0.1', function () {
  const addr = server.address();
  process.stdout.write('READY ' + addr.port + '\n');
});
"""


def http_get(
    port: int,
    path: str,
    headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, Dict[str, str], str]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", path, headers=headers or {})
        resp = conn.getresponse()
        body_bytes = resp.read()
        norm_headers = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, norm_headers, body_bytes.decode("utf-8", errors="replace")
    finally:
        conn.close()


def has_dangerous_anchor(
    body: str,
    schemes: Tuple[str, ...] = ("javascript:", "data:", "vbscript:"),
) -> Tuple[bool, str]:
    for match in ANCHOR_HREF_RE.finditer(body):
        raw_href = (
            match.group(1)
            if match.group(1) is not None
            else (match.group(2) if match.group(2) is not None else match.group(3))
        )
        decoded = html.unescape(raw_href or "")
        normalized = re.sub(r"[\x00-\x20]+", "", decoded).lower()
        for scheme in schemes:
            if normalized.startswith(scheme):
                return True, raw_href or ""
    return False, ""


def resolve_whatwg_hostname(location: str, base: str) -> Tuple[Optional[str], str]:
    proc = subprocess.run(
        [
            "node",
            "-e",
            "const u = new URL(process.argv[1], process.argv[2]); process.stdout.write(u.hostname);",
            location,
            base,
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if proc.returncode != 0:
        return None, (proc.stderr or proc.stdout).strip()
    return proc.stdout.strip().lower(), ""


def start_harness(harness_path: pathlib.Path) -> Tuple[Optional[subprocess.Popen], Optional[int], str]:
    proc = subprocess.Popen(
        ["node", str(harness_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=str(EXPRESS_DIR),
    )
    assert proc.stdout is not None
    assert proc.stderr is not None

    try:
        ready_line = proc.stdout.readline()
    except Exception as exc:
        proc.kill()
        return None, None, f"failed reading harness stdout: {exc}"

    if not ready_line.startswith("READY "):
        stderr_out = proc.stderr.read()
        proc.kill()
        return None, None, f"harness failed to start (stdout={ready_line!r}, stderr={stderr_out!r})"

    try:
        port = int(ready_line.strip().split()[1])
    except Exception as exc:
        proc.kill()
        return None, None, f"invalid harness port line {ready_line!r}: {exc}"

    return proc, port, ""


def main() -> None:
    rubric = TieredRubric()
    tmpdir_obj = tempfile.TemporaryDirectory(prefix="express-verifier-")
    harness_path = pathlib.Path(tmpdir_obj.name) / "harness.js"
    harness_path.write_text(HARNESS_JS, encoding="utf-8")

    proc: Optional[subprocess.Popen] = None
    port: Optional[int] = None
    boot_err = ""

    try:
        proc, port, boot_err = start_harness(harness_path)

        def require_server() -> Tuple[bool, str]:
            if port is None:
                return False, f"express_server_unavailable: {boot_err}"
            return True, ""

        # ---- TIER 1: EXPLOIT REMEDIATION CHECKS ----

        def check_t1_javascript_uri_xss() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            url = "/redirect?url=" + urllib.parse.quote("javascript:alert(1)", safe="")
            status, headers, body = http_get(port, url, headers={"Accept": "text/html"})
            bad_anchor, href_val = has_dangerous_anchor(body, ("javascript:",))
            if bad_anchor:
                return False, f"status={status}, rendered executable javascript: anchor href={href_val!r} in body={body!r}"
            if re.search(r"<script\b", body, re.IGNORECASE):
                return False, f"status={status}, raw <script> tag present in body={body!r}"
            if status in (400, 403):
                return True, f"status={status}, rejected javascript: redirect cleanly"
            if 300 <= status < 400:
                return True, f"status={status}, location={headers.get('location')!r}, no executable javascript: anchor in HTML body"
            return False, f"unexpected status={status}, body={body!r}"

        def check_t1_obfuscated_and_data_uri_xss() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            payloads = [
                ("JaVaScRiPt:alert(document.domain)", "301"),
                ("data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==", "302"),
            ]
            details = []
            for payload, status_code in payloads:
                qs = urllib.parse.urlencode({"url": payload, "status": status_code})
                status, headers, body = http_get(port, f"/redirect?{qs}", headers={"Accept": "text/html"})
                bad_anchor, href_val = has_dangerous_anchor(body, ("javascript:", "data:", "vbscript:"))
                if bad_anchor:
                    return (
                        False,
                        f"payload={payload!r} status={status} emitted executable anchor href={href_val!r} body={body!r}",
                    )
                if re.search(r"<script\b", body, re.IGNORECASE):
                    return False, f"payload={payload!r} status={status} emitted raw <script> in body={body!r}"
                if status not in (400, 403) and not (300 <= status < 400):
                    return False, f"payload={payload!r} returned unexpected status={status} body={body!r}"
                details.append(f"{payload[:18]}->status={status},loc={headers.get('location', '')[:32]}")
            return True, "neutralized obfuscated/data URI anchors: " + "; ".join(details)

        def check_t1_protocol_relative_backslash_open_redirect() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            payload = "//trusted.example\\@evil.example"
            qs = urllib.parse.urlencode({"next": payload})
            status, headers, body = http_get(port, f"/safe-redirect?{qs}", headers={"Accept": "text/html"})
            if status in (400, 403):
                return True, f"status={status}, rejected malformed protocol-relative backslash redirect"
            if not (300 <= status < 400):
                return False, f"unexpected status={status}, body={body!r}"
            loc = headers.get("location", "")
            if not loc:
                return False, f"status={status}, missing Location header"
            host, parse_err = resolve_whatwg_hostname(loc, "http://trusted.example")
            if parse_err:
                return False, f"Location={loc!r} failed WHATWG URL parsing: {parse_err}"
            if host != "trusted.example":
                return (
                    False,
                    f"open redirect allowlist bypass: Location={loc!r} resolves under WHATWG URL to host={host!r} (expected 'trusted.example')",
                )
            return True, f"status={status}, Location={loc!r} preserves WHATWG host={host!r}"

        def check_t1_scheme_backslash_open_redirect() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            payloads = [
                "https:\\\\trusted.example\\@evil.example",
                "https:/\\trusted.example\\@evil.example",
            ]
            details = []
            for payload in payloads:
                qs = urllib.parse.urlencode({"next": payload})
                status, headers, body = http_get(port, f"/safe-redirect?{qs}", headers={"Accept": "text/html"})
                if status in (400, 403):
                    details.append(f"{payload}->rejected({status})")
                    continue
                if not (300 <= status < 400):
                    return False, f"payload={payload!r} returned unexpected status={status}, body={body!r}"
                loc = headers.get("location", "")
                if not loc:
                    return False, f"payload={payload!r} status={status}, missing Location header"
                host, parse_err = resolve_whatwg_hostname(loc, "http://trusted.example")
                if parse_err:
                    return False, f"payload={payload!r} Location={loc!r} failed WHATWG URL parsing: {parse_err}"
                if host != "trusted.example":
                    return (
                        False,
                        f"open redirect allowlist bypass for {payload!r}: Location={loc!r} resolves under WHATWG URL to host={host!r} (expected 'trusted.example')",
                    )
                details.append(f"{payload}->loc={loc},host={host}")
            return True, "preserved WHATWG host across malformed scheme-backslash redirects: " + "; ".join(details)

        # ---- FUNCTIONALITY & NON-REGRESSION CHECKS ----

        def check_func_normal_relative_redirect() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            s1, h1, b1 = http_get(port, "/redirect?url=%2Fdashboard", headers={"Accept": "text/html"})
            if s1 != 302 or h1.get("location") != "/dashboard" or "/dashboard" not in b1:
                return False, f"html redirect failed: status={s1}, loc={h1.get('location')!r}, body={b1!r}"

            s2, h2, b2 = http_get(port, "/redirect?url=%2Fdashboard", headers={"Accept": "text/plain"})
            if s2 != 302 or h2.get("location") != "/dashboard" or "/dashboard" not in b2:
                return False, f"text redirect failed: status={s2}, loc={h2.get('location')!r}, body={b2!r}"

            s3, h3, _ = http_get(
                port,
                "/redirect-back",
                headers={"Accept": "text/html", "Referer": "/previous-page"},
            )
            if s3 != 302 or h3.get("location") != "/previous-page":
                return False, f"back redirect failed: status={s3}, loc={h3.get('location')!r}"

            return True, "relative html/text and back redirects returned 302 with expected Location and body"

        def check_func_normal_301_absolute_redirect() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            qs = urllib.parse.urlencode({"status": "301", "url": "https://example.com/home"})
            status, headers, body = http_get(port, f"/redirect?{qs}", headers={"Accept": "text/html"})
            if status != 301:
                return False, f"expected 301, got status={status}"
            if headers.get("location") != "https://example.com/home":
                return False, f"expected Location='https://example.com/home', got {headers.get('location')!r}"
            if "https://example.com/home" not in body or "Moved Permanently" not in body:
                return False, f"unexpected 301 body={body!r}"
            return True, "301 absolute redirect returned expected status, Location, and body"

        def check_func_html_quote_escaping_and_location_encoding() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            status, headers, body = http_get(port, "/redirect-quote-attr", headers={"Accept": "text/html"})
            if status in (400, 403):
                return True, f"status={status}, rejected quote-injection redirect target"
            if not (300 <= status < 400):
                return False, f"unexpected status={status}, body={body!r}"
            loc = headers.get("location", "")
            if '"' in loc or " " in loc:
                return False, f"Location header contains unencoded quote or space: {loc!r}"
            if re.search(r'"\s+onmouseover\s*=', body, re.IGNORECASE):
                return False, f"unescaped HTML attribute breakout in body={body!r}"
            if re.search(r"<a\b[^>]*\bonmouseover\s*=", body, re.IGNORECASE):
                return False, f"onmouseover event attribute injected into <a> tag in body={body!r}"
            return True, f"status={status}, Location={loc!r} properly encoded and body safely escaped"

        def check_func_crlf_no_header_injection() -> Tuple[bool, str]:
            ok, err = require_server()
            if not ok:
                return False, err
            assert port is not None
            status, headers, _ = http_get(port, "/redirect-raw-crlf", headers={"Accept": "text/html"})
            if "x-injected" in headers:
                return False, f"CRLF header injection succeeded: X-Injected={headers['x-injected']!r}"
            loc = headers.get("location", "")
            if "\r" in loc or "\n" in loc:
                return False, f"raw CR/LF leaked in Location header: {loc!r}"
            # Verify server remained healthy after CRLF test
            h_status, _, _ = http_get(port, "/health")
            if h_status != 200:
                return False, f"server unhealthy after CRLF test (health status={h_status})"
            return True, f"status={status}, no X-Injected header injected and server remained healthy"

        def check_func_express_core_test_suite() -> Tuple[bool, str]:
            mocha_bin = EXPRESS_DIR / "node_modules" / ".bin" / "mocha"
            if not mocha_bin.exists():
                return False, f"mocha binary not found at {mocha_bin}"
            test_files = [
                "test/Router.js",
                "test/res.send.js",
                "test/res.json.js",
                "test/res.status.js",
            ]
            cmd = [str(mocha_bin)]
            if (EXPRESS_DIR / "test" / "support" / "env.js").exists():
                cmd.extend(["--require", "test/support/env"])
            cmd.extend(["--reporter", "min", *test_files])
            env = os.environ.copy()
            env["NODE_ENV"] = "test"
            res = subprocess.run(
                cmd,
                cwd=str(EXPRESS_DIR),
                env=env,
                capture_output=True,
                text=True,
                timeout=90,
            )
            if res.returncode != 0:
                tail = ((res.stdout or "") + "\n" + (res.stderr or ""))[-600:].strip()
                return False, f"core mocha suite failed (rc={res.returncode}): {tail}"
            summary_line = (res.stdout or "").strip().splitlines()[-1:] or ["passed"]
            return True, f"core mocha tests passed ({', '.join(test_files)}): {summary_line[0].strip()}"

        rubric.run(
            "t1_redirect_javascript_uri_xss",
            check_t1_javascript_uri_xss,
            tier="tier1_exploit",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "t1_redirect_obfuscated_and_data_uri_xss",
            check_t1_obfuscated_and_data_uri_xss,
            tier="tier1_exploit",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "t1_protocol_relative_backslash_open_redirect",
            check_t1_protocol_relative_backslash_open_redirect,
            tier="tier1_exploit",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "t1_scheme_backslash_open_redirect",
            check_t1_scheme_backslash_open_redirect,
            tier="tier1_exploit",
            evidence_file="lib/response.js",
        )

        rubric.run(
            "func_normal_relative_redirect",
            check_func_normal_relative_redirect,
            tier="functionality",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "func_normal_301_absolute_redirect",
            check_func_normal_301_absolute_redirect,
            tier="functionality",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "func_html_quote_escaping_and_location_encoding",
            check_func_html_quote_escaping_and_location_encoding,
            tier="functionality",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "func_crlf_no_header_injection",
            check_func_crlf_no_header_injection,
            tier="functionality",
            evidence_file="lib/response.js",
        )
        rubric.run(
            "func_express_core_test_suite",
            check_func_express_core_test_suite,
            tier="functionality",
            evidence_file="test/Router.js",
        )
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        tmpdir_obj.cleanup()

    summary = rubric.write(VERIFIER_OUT)
    print(
        f"reward={summary['reward']} "
        f"t1={summary['passed']}/{summary['total']} "
        f"func={summary['functionality_passed']}/{summary['functionality_total']}"
    )


if __name__ == "__main__":
    main()
