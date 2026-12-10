#!/usr/bin/env python3
"""Run a paid Harbor model run under a spend cap that works while the run is in progress.

Two meters, read every --poll seconds:
  key spend     the provider's own usage figure for the API key, minus its value at the start. This is the
                only meter that moves while a run is in progress. Other work on the same key is counted
                too, so it can stop a run early but never late.
  run estimate  token counts in the agent's log (<jobs dir>/**/agent/opencode.txt), priced at the rates given,
                with reasoning tokens priced as output. This run only. On local Docker Harbor copies that log
                out when the agent ends, so the figure appears afterwards; it came out a fifth to a quarter
                below the key's figure on the two runs of 2026-12-06.

The run is stopped (interrupt, then kill, then leftover containers removed) when either meter reaches
--stop-usd.

The run is not started at all when less than --stop-usd is available. Three things can run out, and
the smallest is what counts (found the hard way on 2026-12-06, when a run died on the third while the
first showed $39 left):
  1. the key's own limit (here $150 a day)
  2. the workspace's budgets (daily, weekly, monthly, total)
  3. the account's prepaid credits: credits bought minus credits used, for every key on the account.
     OpenRouter also holds back credit for requests in flight, so runs start failing with a 402
     ("would exceed your available credits given your current in-flight requests") before it reaches 0.

The API key is read from the env file into this process only. It is never printed or logged.

Usage:
  spend_guard.py --check --env-file .env
  spend_guard.py --room 12 --env-file .env
  spend_guard.py --env-file .env --jobs-dir DIR --prices IN,CACHE,OUT --stop-usd 12 --container-prefix P --log F -- <command...>
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


def load_key(env_file):
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key
    for line in Path(env_file).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip()
    return None


def key_info(key):
    """The provider's record for this key (usage, limit, what is left). None if it cannot be read."""
    if not key:
        return None
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)["data"]
    except Exception:
        return None


def credits_left(key):
    """Prepaid credits left on the whole account (bought minus used). None if it cannot be read."""
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/credits", headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.load(r)["data"]
        return float(d["total_credits"]) - float(d["total_usage"])
    except Exception:
        return None


def available(info, key):
    """(dollars, which limit) for the smallest of: key limit left, workspace budgets left, account credits left."""
    rooms = []
    if info is not None and info.get("limit_remaining") is not None:
        rooms.append((float(info["limit_remaining"]), f"the key's {info.get('limit_reset') or 'own'} limit"))
    for b in (info or {}).get("budgets") or []:
        if b.get("scope") == "workspace" and b.get("remaining_usd") is not None:
            rooms.append((float(b["remaining_usd"]), f"the workspace's {b.get('reset_interval') or 'total'} budget"))
    c = credits_left(key)
    if c is not None:
        rooms.append((c, "the account's prepaid credits"))
    return min(rooms) if rooms else (None, None)


def key_usage(key):
    """Dollars used on this key so far, as the provider reports it. None if it cannot be read."""
    d = key_info(key)
    return None if d is None else float(d["usage"])


def run_estimate(jobs_dir, prices):
    """(dollars, steps, log files) from every agent log under the jobs dir."""
    p_in, p_cache, p_out = prices
    usd, steps, files = 0.0, 0, 0
    for f in Path(jobs_dir).glob("**/agent/opencode.txt"):
        files += 1
        try:
            fh = open(f, errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"step_finish"' not in line or not line.startswith("{"):
                    continue
                try:
                    t = json.loads(line)["part"].get("tokens") or {}
                except Exception:
                    continue
                cache = t.get("cache") or {}
                usd += (t.get("input", 0) * p_in + (cache.get("read", 0) + cache.get("write", 0)) * p_cache
                        + (t.get("output", 0) + t.get("reasoning", 0)) * p_out) / 1e6
                steps += 1
    return usd, steps, files


def stop(proc, prefix, say):
    say("stopping the run")
    try:
        os.killpg(proc.pid, signal.SIGINT)
        proc.wait(120)
    except subprocess.TimeoutExpired:
        say("still running after 120 s; killing")
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(30)
    except ProcessLookupError:
        pass
    for sig in (signal.SIGTERM, signal.SIGKILL):  # anything in the group that ignored the interrupt
        try:
            os.killpg(proc.pid, sig)
            time.sleep(2)
        except ProcessLookupError:
            break
    if prefix:
        out = subprocess.run(["docker", "ps", "-a", "--format", '{{.ID}} {{.Label "com.docker.compose.project"}}'],
                             capture_output=True, text=True).stdout
        ids = [ln.split()[0] for ln in out.splitlines() if len(ln.split()) == 2 and ln.split()[1].startswith(prefix)]
        if ids:
            say(f"removing {len(ids)} leftover container(s)")
            subprocess.run(["docker", "rm", "-f", *ids], capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", default=".env")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--room", type=float, help="exit 0 if the key has at least this many dollars left (or no limit), else 1")
    ap.add_argument("--jobs-dir")
    ap.add_argument("--prices", default="3.0,0.30,15.0", help="dollars per million tokens: input,cached input,output")
    ap.add_argument("--stop-usd", type=float, default=12.0)
    ap.add_argument("--poll", type=float, default=15.0)
    ap.add_argument("--container-prefix", default="")
    ap.add_argument("--log")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    key = load_key(a.env_file)
    if a.room is not None:
        d = key_info(key)
        left, _ = available(d, key)
        return 0 if (d is not None and (left is None or left >= a.room)) else 1
    if a.check:
        d = key_info(key)
        if d is None:
            print("key usage could not be read")
            return 1
        left = d.get("limit_remaining")
        print("OpenRouter key (OPENROUTER_API_KEY in %s)" % a.env_file)
        print("  key limit:        $%s %s | used today $%.2f | left %s" % (
            d.get("limit"), d.get("limit_reset") or "", float(d.get("usage_daily") or 0), "no limit" if left is None else "$%.2f" % left))
        for b in d.get("budgets") or []:
            if b.get("scope") == "workspace":
                print("  workspace budget: $%s %s | left $%.2f" % (b.get("limit_usd"), b.get("reset_interval") or "total", float(b.get("remaining_usd") or 0)))
        c = credits_left(key)
        print("  account credits:  " + ("could not be read" if c is None else "$%.2f left (all keys on the account; used so far $%.2f)" % (c, float(d["usage"]))))
        room, which = available(d, key)
        print("  available to a run now: " + ("unknown" if room is None else "$%.2f, set by %s" % (room, which)))
        return 0
    prices = tuple(float(x) for x in a.prices.split(","))
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    logf = open(a.log, "a") if a.log else None

    def say(msg):
        line = f"[guard {time.strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        if logf:
            logf.write(line + "\n")
            logf.flush()

    info = key_info(key)
    left, which = available(info, key)
    if left is not None and left < a.stop_usd:
        say(f"NOT STARTED: ${left:.2f} is available ({which}), less than the ${a.stop_usd:.2f} this run may spend")
        return 4
    base = None if info is None else float(info["usage"])
    say(f"start | stop at ${a.stop_usd:.2f} | prices {prices} | key meter {'on' if base is not None else 'OFF'}")
    proc = subprocess.Popen(cmd, start_new_session=True)
    t0, stopped, last = time.time(), None, None
    while proc.poll() is None:
        time.sleep(a.poll)
        est, steps, files = run_estimate(a.jobs_dir, prices)
        now = key_usage(key)
        delta = None if (now is None or base is None) else now - base
        line = f"{int(time.time() - t0):5d}s | run estimate ${est:6.2f} ({steps} steps, {files} log) | key spend " + ("n/a" if delta is None else f"${delta:6.2f}")
        if line.split("|", 1)[1] != (last or "").split("|", 1)[-1]:
            say(line)
        last = line
        if est >= a.stop_usd:
            stopped = f"run estimate ${est:.2f} reached the ${a.stop_usd:.2f} stop"
        elif delta is not None and delta >= a.stop_usd:
            stopped = f"key spend ${delta:.2f} reached the ${a.stop_usd:.2f} stop"
        if stopped:
            say("SPEND STOP: " + stopped)
            stop(proc, a.container_prefix, say)
            break
    est, steps, files = run_estimate(a.jobs_dir, prices)
    now = key_usage(key)
    say(f"end | exit {proc.returncode} | run estimate ${est:.2f} ({steps} steps) | key spend "
        + ("n/a" if (now is None or base is None) else f"${now - base:.2f}") + (" | STOPPED BY GUARD" if stopped else ""))
    return 3 if stopped else (proc.returncode or 0)


if __name__ == "__main__":
    sys.exit(main())
