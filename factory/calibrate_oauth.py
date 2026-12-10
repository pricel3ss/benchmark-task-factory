#!/usr/bin/env python3
"""Zero-OpenRouter-cost Harbor calibration runner using local subscription OAuth logins.

Supports:
  - codex  : OpenAI Codex subscription via ~/.codex/auth.json (CODEX_FORCE_AUTH_JSON=1)
  - claude : Anthropic Claude Code subscription via CLAUDE_CODE_OAUTH_TOKEN (CLAUDE_FORCE_OAUTH=1)
  - gemini : Google Gemini CLI subscription via ~/.gemini/oauth_creds.json (GEMINI_FORCE_OAUTH=1)

Usage:
  python3 -m factory.calibrate_oauth --doctor
  python3 -m factory.calibrate_oauth \
      --task benchmarks/cyber-zenpatient-v1/zenpatient-01-multi-tenant-auth-hardening \
      --providers codex claude gemini \
      --env modal \
      --out-dir runs/oauth-canary
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
OAUTH_ENV_FILE = REPO_ROOT / ".env.oauth"


def load_oauth_env() -> Dict[str, str]:
    loaded: Dict[str, str] = {}
    if OAUTH_ENV_FILE.exists():
        for raw in OAUTH_ENV_FILE.read_text().splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            loaded[k.strip()] = v.strip().strip('"').strip("'")
    return loaded


def detect_codex_default_model() -> str:
    cfg = Path.home() / ".codex" / "config.toml"
    if cfg.exists():
        m = re.search(r'^\s*model\s*=\s*"([^"]+)"', cfg.read_text(), re.MULTILINE)
        if m:
            model = m.group(1)
            return model if "/" in model else f"openai/{model}"
    return "openai/gpt-6.1-sol"


@dataclass
class ProviderSpec:
    name: str
    harbor_agent: str
    default_model: str
    allow_hosts: List[str]
    unset_keys: List[str]


PROVIDERS: Dict[str, ProviderSpec] = {
    "codex": ProviderSpec(
        name="codex",
        harbor_agent="codex",
        default_model=detect_codex_default_model(),
        allow_hosts=["chatgpt.com", "auth.openai.com", "api.openai.com"],
        unset_keys=["OPENAI_API_KEY", "CODEX_API_KEY", "OPENROUTER_API_KEY"],
    ),
    "claude": ProviderSpec(
        name="claude",
        harbor_agent="claude-code",
        default_model="anthropic/claude-sonnet-4-6",
        allow_hosts=["api.anthropic.com", "claude.ai", "console.anthropic.com", "platform.claude.com"],
        unset_keys=["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "OPENROUTER_API_KEY"],
    ),
    "gemini": ProviderSpec(
        name="gemini",
        harbor_agent="gemini-cli",
        default_model="google/gemini-2.5-pro",
        allow_hosts=[
            "generativelanguage.googleapis.com",
            "oauth2.googleapis.com",
            "cloudcode-pa.googleapis.com",
            "accounts.google.com",
        ],
        unset_keys=["GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENROUTER_API_KEY"],
    ),
}


def check_provider_auth(name: str, file_env: Dict[str, str]) -> tuple[bool, str, Dict[str, str]]:
    if name == "codex":
        p = Path.home() / ".codex" / "auth.json"
        if p.exists() and p.stat().st_size > 10:
            return True, f"READY ({p})", {"CODEX_FORCE_AUTH_JSON": "1", "CODEX_AUTH_JSON_PATH": str(p)}
        return False, f"MISSING {p} — run `codex login` or sign into Codex app", {}

    if name == "claude":
        tok = (os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or file_env.get("CLAUDE_CODE_OAUTH_TOKEN") or "").strip()
        if tok:
            return True, "READY (CLAUDE_CODE_OAUTH_TOKEN set)", {
                "CLAUDE_FORCE_OAUTH": "1",
                "CLAUDE_CODE_OAUTH_TOKEN": tok,
            }
        return (
            False,
            "MISSING CLAUDE_CODE_OAUTH_TOKEN — run `claude setup-token` in your terminal, then add "
            "`CLAUDE_CODE_OAUTH_TOKEN=<token>` to .env.oauth",
            {},
        )

    if name == "gemini":
        p_str = os.environ.get("GEMINI_OAUTH_CREDS_PATH") or file_env.get("GEMINI_OAUTH_CREDS_PATH") or str(Path.home() / ".gemini" / "oauth_creds.json")
        p = Path(p_str).expanduser()
        if p.exists() and p.stat().st_size > 10:
            return True, f"READY ({p})", {"GEMINI_FORCE_OAUTH": "1", "GEMINI_OAUTH_CREDS_PATH": str(p)}
        return (
            False,
            f"MISSING {p} — run `npx @google/gemini-cli` once and complete Google OAuth sign-in",
            {},
        )

    return False, f"Unknown provider: {name}", {}


def run_doctor() -> int:
    file_env = load_oauth_env()
    print("=== Local Subscription OAuth Readiness ($0 OpenRouter Spend) ===")
    harbor_bin = shutil.which("harbor") or str(Path.home() / ".local" / "bin" / "harbor")
    print(f"harbor CLI : {harbor_bin} ({'FOUND' if Path(harbor_bin).exists() else 'NOT FOUND'})")
    print(f".env.oauth : {OAUTH_ENV_FILE} ({'exists' if OAUTH_ENV_FILE.exists() else 'not created yet'})")
    print("")
    ready_count = 0
    for name, spec in PROVIDERS.items():
        ok, msg, _ = check_provider_auth(name, file_env)
        status = "OK  " if ok else "WAIT"
        if ok:
            ready_count += 1
        print(f"  [{status}] {name:<7} ({spec.harbor_agent:<11}, default={spec.default_model}) -> {msg}")
    print("")
    print("Note: Harbor's built-in `grok-build` and `muse-code` adapters currently require XAI_API_KEY / META_API_KEY (no OAuth mode yet).")
    print(f"Ready OAuth providers: {ready_count}/3")
    return 0


def find_latest_details(jobs_dir: Path) -> Optional[dict]:
    candidates = sorted(jobs_dir.glob("*/*/verifier/details.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        return None
    try:
        return json.loads(candidates[0].read_text())
    except Exception:
        return None


def find_latest_result(jobs_dir: Path) -> Optional[dict]:
    candidates = sorted(jobs_dir.glob("*/result.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        return None
    try:
        return json.loads(candidates[0].read_text())
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Harbor evaluations using local subscription OAuth logins ($0 OpenRouter cost).")
    ap.add_argument("--doctor", action="store_true", help="Check which local subscription OAuth logins are ready.")
    ap.add_argument("--task", type=Path, help="Path to a Harbor task directory.")
    ap.add_argument("--providers", nargs="+", default=["codex", "claude", "gemini"], choices=list(PROVIDERS.keys()))
    ap.add_argument("--env", default="modal", choices=["modal", "docker", "daytona"])
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--effort", default="high", help="Reasoning effort passed to agent (e.g. high, medium, low).")
    ap.add_argument("--out-dir", type=Path, default=Path("runs/oauth-canary"))
    ap.add_argument("--codex-model", default=None)
    ap.add_argument("--claude-model", default=None)
    ap.add_argument("--gemini-model", default=None)
    args = ap.parse_args()

    if args.doctor:
        return run_doctor()

    if not args.task or not args.task.exists():
        print("ERROR: --task must point to an existing Harbor task directory (or use --doctor).", file=sys.stderr)
        return 2

    file_env = load_oauth_env()
    model_overrides = {
        "codex": args.codex_model,
        "claude": args.claude_model,
        "gemini": args.gemini_model,
    }

    harbor_bin = shutil.which("harbor") or str(Path.home() / ".local" / "bin" / "harbor")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    results = []

    for name in args.providers:
        spec = PROVIDERS[name]
        ok, msg, extra_env = check_provider_auth(name, file_env)
        if not ok:
            print(f"[SKIP] {name}: {msg}")
            results.append({"provider": name, "status": "SKIPPED", "reason": msg})
            continue

        model = model_overrides[name] or spec.default_model
        prov_dir = args.out_dir / name
        env = os.environ.copy()
        env["PATH"] = f"{Path.home() / '.local' / 'bin'}:{Path.home() / '.orbstack' / 'bin'}:/usr/local/bin:{env.get('PATH', '')}"
        for k in spec.unset_keys:
            env.pop(k, None)
        env.update(extra_env)

        cmd = [
            harbor_bin,
            "run",
            "-p",
            str(args.task),
            "--env",
            args.env,
            "--agent",
            spec.harbor_agent,
            "-m",
            model,
            "-k",
            str(args.k),
            "-n",
            "1",
            "--jobs-dir",
            str(prov_dir),
        ]
        for host in spec.allow_hosts:
            cmd.extend(["--allow-agent-host", host])
        if args.effort and name in ("claude", "codex"):
            cmd.extend(["--ak", f"reasoning_effort={args.effort}"])

        print(f"[RUN ] {name} ({spec.harbor_agent} / {model}) on {args.env} -> {prov_dir}")
        t0 = time.time()
        proc = subprocess.run(cmd, env=env)
        elapsed = round(time.time() - t0, 1)

        details = find_latest_details(prov_dir) or {}
        res_json = find_latest_result(prov_dir) or {}
        row = {
            "provider": name,
            "agent": spec.harbor_agent,
            "model": model,
            "status": "OK" if proc.returncode == 0 else f"EXIT_{proc.returncode}",
            "elapsed_sec": elapsed,
            "reward": details.get("reward"),
            "partial_score": details.get("partial_score"),
            "passed": details.get("passed"),
            "total": details.get("total"),
            "n_errors": res_json.get("stats", {}).get("n_errors"),
            "jobs_dir": str(prov_dir),
        }
        results.append(row)
        print(
            f"[DONE] {name} | {row['status']} | {elapsed}s | "
            f"reward={row['reward']} | partial={row['partial_score']} ({row['passed']}/{row['total']})"
        )

    summary_json = args.out_dir / "summary.json"
    summary_json.write_text(json.dumps({"task": str(args.task), "env": args.env, "results": results}, indent=2))

    md_lines = [
        f"# Local Subscription OAuth Calibration Report (`{args.task.name}`)",
        "",
        "| Provider | Agent | Model | Status | Time (s) | Strict Reward | Partial Score |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for r in results:
        if r["status"] == "SKIPPED":
            md_lines.append(f"| `{r['provider']}` | — | — | SKIPPED | — | — | {r.get('reason', '')} |")
        else:
            part = f"{r['partial_score']} ({r['passed']}/{r['total']})" if r["partial_score"] is not None else "—"
            md_lines.append(
                f"| `{r['provider']}` | `{r['agent']}` | `{r['model']}` | {r['status']} | {r['elapsed_sec']} | {r['reward']} | {part} |"
            )
    (args.out_dir / "OAUTH_SUMMARY.md").write_text("\n".join(md_lines) + "\n")
    print(f"\nWrote {args.out_dir / 'OAUTH_SUMMARY.md'} and {summary_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
