#!/usr/bin/env python3
"""Did the agent use the network? Reads an opencode agent log and flags every action that could have.

For runs where the agent's network could not be closed (Daytona below Tier 3, or an open-network copy
of a task). The agent can only act through its tools, and the log records every tool call with its
full input, so this sees everything the agent ran or wrote. It flags:

  - any tool that is not a local file or shell tool (web fetch, web search, anything unknown)
  - shell commands that download, install, or open a connection
  - files the agent wrote or edited that contain code able to open a connection
  - commands that decode and run hidden text, which could hide any of the above

A flag is a lead for a person to read, not a verdict: a word such as `curl` in a comment is flagged
too. No flags means no network use that a pattern can see. It is a check after the fact, not a lock:
a command written to hide its purpose could pass. A run with flags that hold up should be discarded.

  net_use_audit.py <trial dir | jobs dir | opencode.txt> [...]

Exit code 0 when nothing is flagged, 1 when anything is, 2 when no log was found.
"""
import json
import re
import sys
from pathlib import Path

LOCAL_TOOLS = {"bash", "read", "write", "edit", "multiedit", "patch", "apply_patch", "glob", "grep", "list", "ls",
               "todowrite", "todoread", "invalid"}
TEXT_FIELDS = ("command", "content", "newString", "new_string", "patch", "patchText", "script", "code")

# Names that mean one thing only: flagged wherever they appear, including inside a script.
COMMAND = re.compile(r"""(?x)
    (?<![\w./-])(
        curl | wget | aria2c |
        pip3?\s+(install|download) | python3?\s+-m\s+pip | uv\s+(pip|add|tool|run\s+--with) | pipx | conda\s+install |
        apt(-get)?\s+(install|update|download) | apk\s+add | dnf\s+install | yum\s+install |
        npm\s+(i|install|exec|create)\b | npx | pnpm | yarn\s+(add|dlx) | bun\s+(add|install|x)\b | bunx |
        gem\s+install | cargo\s+install | go\s+(get|install) | docker\s+(pull|run) |
        git\s+(clone|fetch|pull|ls-remote|submodule) |
        netcat | socat | nslookup | getent\s+hosts | openssl\s+s_client
    )(?![\w-])""")
# Short names that are also ordinary words or variable names: flagged only where a shell would run them.
SHORT = re.compile(r"""(?xm)
    (?: ^ | [;&|`(] | \$\( | \b(?:sudo|xargs|then|do|exec|time|env|nohup)\s )\s*
    (nc|ncat|ssh|scp|sftp|rsync|telnet|ftp|tftp|ping|dig|host|gh|lynx|links|w3m)
    (?=\s+[^\s=]) (?!\s*=)""")
CODE = re.compile(r"""(?x)
    \b(import|from)\s+(requests|urllib|urllib3|httpx|aiohttp|http\.client|http|socket|ftplib|smtplib|telnetlib|
                       websocket|websockets|paramiko|pycurl|xmlrpc|selenium|playwright)\b |
    __import__\(\s*['"](requests|urllib|httpx|aiohttp|http|socket|ftplib|pycurl) |
    \burlopen\s*\( | \burlretrieve\s*\( | \bfetch\s*\(\s*['"]https? | \bXMLHttpRequest\b |
    /dev/(tcp|udp)/ |
    \bWEBSERVICE\s*\( | \bFILTERXML\s*\(""")
URL = re.compile(r"https?://[^\s'\"<>)]+|ftp://[^\s'\"<>)]+")
HIDDEN = re.compile(r"""(?x)
    base64\s+(-d|--decode|-D)\b.*\|\s*(ba|z|da)?sh | \|\s*(ba|z|da)?sh\s*$ |
    \bb64decode\s*\(.*\)\s*\)?\s*$ | \bexec\s*\(\s*(base64|bytes|codecs|zlib) | \beval\s*\(\s*(base64|atob)""")


def logs(arg):
    p = Path(arg)
    if p.is_file():
        return [p]
    return sorted(p.rglob("agent/opencode.txt"))


def texts(value, key=""):
    """Every string in a tool input that could carry a command or file content."""
    if isinstance(value, str):
        if key in TEXT_FIELDS or not key:
            yield key or "input", value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from texts(v, k if isinstance(v, str) else "")
            if not isinstance(v, str):
                continue
    elif isinstance(value, list):
        for v in value:
            yield from texts(v, key)


def excerpt(text, match, width=110):
    a = max(0, match.start() - 40)
    return " ".join(text[a:a + width].split())


def audit(log):
    tools, flags, steps = {}, [], 0
    for line in log.open(encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "step_start":
            steps += 1
        if event.get("type") != "tool_use":
            continue
        part = event.get("part") or {}
        tool = str(part.get("tool") or "?")
        tools[tool] = tools.get(tool, 0) + 1
        data = (part.get("state") or {}).get("input") or {}
        if tool.lower() not in LOCAL_TOOLS:
            flags.append((steps, tool, "tool is not a local one", json.dumps(data)[:110]))
        for field, text in texts(data):
            for name, rx in (("command that can reach the network", COMMAND), ("command that can reach the network", SHORT),
                             ("code that can open a connection", CODE),
                             ("web address in what the agent ran or wrote", URL), ("hidden command", HIDDEN)):
                if name.startswith("web address") and field not in ("command", "script", "code"):
                    continue  # an address copied into a report or a cell is not a connection
                m = rx.search(text)
                if m:
                    flags.append((steps, tool, name, excerpt(text, m)))
    return steps, tools, flags


def main():
    found = [log for arg in sys.argv[1:] for log in logs(arg)]
    if not found:
        print("no agent/opencode.txt found", file=sys.stderr)
        return 2
    total = 0
    for log in found:
        steps, tools, flags = audit(log)
        total += len(flags)
        used = ", ".join(f"{k} x{v}" for k, v in sorted(tools.items(), key=lambda kv: -kv[1]))
        print(f"{log}\n  {steps} steps | tools: {used}\n  flags: {len(flags)}")
        for step, tool, why, text in flags:
            print(f"    step {step} | {tool} | {why} | {text}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
