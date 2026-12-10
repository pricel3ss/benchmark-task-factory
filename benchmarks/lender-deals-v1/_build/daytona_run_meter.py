#!/usr/bin/env python3
"""What have the agents in this task's Daytona sandboxes spent so far? A meter for these runs only.

The provider's figure for an API key counts every session that uses the key, so on a shared key it
cannot say what one run has spent. This reads the token counts from the agent's own log inside each
live sandbox of one task and prices them per model. Nothing is written into a sandbox.

Run with the Python that has the Daytona SDK (Harbor's tool Python):

  ~/.local/share/uv/tools/harbor/bin/python daytona_run_meter.py --env-file .env --task NAME
  ... --watch 60 --run-pid P --state F --log F     # a line a minute until process P (the run) has gone
  ... --watch 60 --run-pid P --stop-usd 60         # and interrupt P's process group when the total reaches $60
  ... --resume-pid G                               # on the way out, wake process G (a guard that was paused)

  ... --key-usage-start 98.29 --key-usage-stop 156.29   # also stop on the OpenRouter key's own figure

Finished runs: once a sandbox is gone its last reading stays in the total. --state keeps the readings
in a file, so the meter can be restarted without losing them.

Two figures, two uses. The per-run figure is an estimate at list prices; on 2026-12-06 it ran about a
fifth above what the key was billed. The key's own all-time usage figure (OpenRouter, variable
OPENROUTER_API_KEY in the env file) is real billing but counts every session on that key, so it can
only over-count this run. --key-usage-stop is the hard cap in real dollars; --stop-usd caps the estimate.
Prices are list prices per million tokens (input, cached input, output), reasoning priced as output
and cache writes at 1.25 times input (the dearest provider's rate).
The Daytona key is read from the env file into this process only. It is never printed.
"""
import argparse
import base64
import json
import os
import signal
import sys
import time
import urllib.request

BASE = "https://app.daytona.io/api"
PRICES = {  # per million tokens: input, cached input, output (factory/calibrate.py PRICE_PER_M, 2026-12-06)
    "google/gemini-4-neon": (3.0, 0.30, 15.0), "google/gemini-4-carbon": (4.0, 0.40, 20.0),
    "openai/gpt-6.2-astra": (8.0, 0.80, 40.0), "openai/gpt-6.2-sol": (2.0, 0.20, 10.0),
    "anthropic/claude-fable-5.2": (8.0, 0.80, 40.0), "anthropic/claude-opus-5.5": (4.0, 0.40, 20.0),
    "anthropic/claude-sonnet-5.5": (2.0, 0.20, 10.0), "meta/muse-wonder": (4.0, 0.40, 20.0),
    "x-ai/grok-4.7": (2.0, 0.20, 6.0),
}
DEAREST = (8.0, 0.80, 40.0)  # used when the model cannot be read: never an under-estimate

INSIDE = r"""
import glob, json, re
fs = glob.glob('/logs/agent/opencode.txt') or glob.glob('/logs/**/opencode.txt', recursive=True)
t = {'input': 0, 'cache': 0, 'cwrite': 0, 'output': 0, 'steps': 0}
if fs:
    for line in open(fs[0], errors='replace'):
        if '"step_finish"' not in line or not line.startswith('{'):
            continue
        try:
            k = json.loads(line)['part'].get('tokens') or {}
        except Exception:
            continue
        c = k.get('cache') or {}
        t['input'] += k.get('input', 0)
        t['cache'] += c.get('read', 0)
        t['cwrite'] += c.get('write', 0)
        t['output'] += k.get('output', 0) + k.get('reasoning', 0)
        t['steps'] += 1
model = ''
for p in glob.glob('/proc/[0-9]*/cmdline'):
    try:
        m = re.search(r'openrouter/([\w./-]+)', open(p, 'rb').read().replace(b'\0', b' ').decode(errors='replace'))
    except Exception:
        continue
    if m and 'python' not in p:
        model = m.group(1)
        break
print(json.dumps(dict(t, model=model, log=bool(fs))))
"""
COMMAND = "echo " + base64.b64encode(INSIDE.encode()).decode() + " | base64 -d | python3 -"


def load_key(env_file):
    for line in open(env_file):
        if line.strip().startswith("DAYTONA_API_KEY="):
            return line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("DAYTONA_API_KEY is not set in " + env_file)


def openrouter_usage(env_file):
    """All-time dollars used on the OpenRouter key in the env file, as OpenRouter reports it; None if unreadable."""
    key = None
    for line in open(env_file):
        if line.strip().startswith("OPENROUTER_API_KEY="):
            key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        return None
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=15) as r:
            return float(json.load(r)["data"]["usage"])
    except Exception:
        return None


def sandboxes(key, task):
    req = urllib.request.Request(BASE + "/sandbox", headers={
        "Authorization": "Bearer " + key, "Accept": "application/json", "User-Agent": "python-urllib"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    items = body.get("items", body) if isinstance(body, dict) else body
    return [s for s in items if (s.get("labels") or {}).get("harbor.environment_name") == task]


def dollars(reading):
    p_in, p_cache, p_out = PRICES.get(reading.get("model") or "", DEAREST)
    return (reading["input"] * p_in + reading["cache"] * p_cache + reading.get("cwrite", 0) * p_in * 1.25
            + reading["output"] * p_out) / 1e6


def read_all(client, key, task, last):
    """Update `last` {sandbox id: reading} from every live sandbox of the task; return the live ids."""
    live = []
    for s in sandboxes(key, task):
        if s.get("state") not in ("started", "STARTED"):
            continue
        live.append(s["id"])
        try:
            r = client.get(s["id"]).process.exec(COMMAND, timeout=60)
            reading = json.loads((r.result or "").strip().splitlines()[-1])
        except Exception as e:  # a sandbox that is closing, or a reply that is not ours
            last.setdefault(s["id"], {"input": 0, "cache": 0, "output": 0, "steps": 0, "model": "", "log": False})
            last[s["id"]]["error"] = type(e).__name__
            continue
        if reading.get("log") or s["id"] not in last:
            if not reading.get("model") and last.get(s["id"], {}).get("model"):
                reading["model"] = last[s["id"]]["model"]  # the agent has ended; keep the name read earlier
            last[s["id"]] = reading
    return live


def line(last, live):
    parts, total = [], 0.0
    for sid, r in sorted(last.items(), key=lambda kv: kv[1].get("model") or "~"):
        if not r.get("log"):
            continue  # a verifier sandbox, or an agent that has not started
        usd = dollars(r)
        total += usd
        name = (r.get("model") or "model?").split("/")[-1]
        parts.append(f"{name} ${usd:.2f} ({r['steps']} steps{'' if sid in live else ', ended'})")
    return total, f"this run ${total:6.2f} | " + (" | ".join(parts) or "no agent log yet") + f" | {len(live)} sandbox(es) live"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", default=".env")
    ap.add_argument("--task", required=True)
    ap.add_argument("--watch", type=int, help="repeat every this many seconds while the run is alive")
    ap.add_argument("--run-pid", type=int, help="the run's process (and process group); the meter ends when it has gone")
    ap.add_argument("--resume-pid", type=int, help="send SIGCONT to this process when the meter ends, however it ends")
    ap.add_argument("--state", help="file that keeps the readings between restarts")
    ap.add_argument("--carry", type=float, default=0.0, help="dollars already spent by earlier batches under the same cap")
    ap.add_argument("--stop-usd", type=float, help="stop when this run's estimate (plus --carry) reaches this")
    ap.add_argument("--key-usage-start", type=float, help="the OpenRouter key's all-time usage when this work began")
    ap.add_argument("--key-usage-stop", type=float, help="stop when the OpenRouter key's all-time usage reaches this")
    ap.add_argument("--log")
    a = ap.parse_args()
    from daytona import Daytona, DaytonaConfig
    key = load_key(a.env_file)
    client = Daytona(DaytonaConfig(api_key=key))

    def say(msg):
        msg = f"[meter {time.strftime('%H:%M:%S')}] {msg}"
        print(msg, flush=True)
        if a.log:
            with open(a.log, "a") as fh:
                fh.write(msg + "\n")

    def alive(pid):
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    last = {}
    if a.state and os.path.exists(a.state):
        last = json.load(open(a.state))
    try:
        while True:
            try:
                live = read_all(client, key, a.task, last)
            except Exception as e:
                say(f"could not read ({type(e).__name__}); trying again")
                live = None
            if live is not None:
                if a.state:
                    with open(a.state + ".tmp", "w") as fh:
                        json.dump(last, fh)
                    os.replace(a.state + ".tmp", a.state)
                total, text = line(last, live)
                total += a.carry
                used = openrouter_usage(a.env_file) if (a.key_usage_stop or a.key_usage_start) else None
                if used is not None:
                    text += f" | OpenRouter key usage ${used:.2f}" + (
                        f" (${used - a.key_usage_start:.2f} since start, all sessions)" if a.key_usage_start else "")
                say(text + (f" | with earlier batches ${total:.2f}" if a.carry else ""))
                over_est = a.stop_usd is not None and total >= a.stop_usd
                over_key = a.key_usage_stop is not None and used is not None and used >= a.key_usage_stop
                if over_est or over_key:
                    say(f"this run's ${total:.2f} reached the ${a.stop_usd:.2f} stop" if over_est else
                        f"the OpenRouter key's usage ${used:.2f} reached the ${a.key_usage_stop:.2f} stop")
                    for sig in (signal.SIGINT, signal.SIGKILL):
                        if not a.run_pid:
                            break
                        try:
                            os.killpg(a.run_pid, sig)
                            say(f"sent {sig.name} to process group {a.run_pid}")
                            time.sleep(30)
                        except ProcessLookupError:
                            break
                    return 3
            if not a.watch:
                return 0
            if a.run_pid and not alive(a.run_pid):
                say("the run has ended")
                return 0
            time.sleep(a.watch)
    finally:
        if a.resume_pid:
            try:
                os.kill(a.resume_pid, signal.SIGCONT)
                say(f"woke process {a.resume_pid}")
            except ProcessLookupError:
                pass


if __name__ == "__main__":
    sys.exit(main())
