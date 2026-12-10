#!/usr/bin/env python3
"""List, and with --delete remove, Daytona sandboxes that Harbor left behind for one task.

A Harbor run on Daytona keeps working inside its sandbox even if the local process is killed, and an
agent in it keeps calling the model. Run this after any run that was stopped early (the spend guard,
Ctrl-C, a crash). Only sandboxes labelled by Harbor with the given task name are touched.

A hold file switches --delete off: while `.daytona_sweep_hold_<task>` exists in the current directory,
sandboxes are only listed. Use it when a second run of the same task is live and an earlier run's
closing sweep would otherwise delete its sandboxes.

The Daytona key is read from the env file into this process only. It is never printed.

  daytona_sweep.py --env-file .env --task charlotte-01-model-to-closing            # list
  daytona_sweep.py --env-file .env --task charlotte-01-model-to-closing --delete   # list and delete
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://app.daytona.io/api"


def call(key, method, path):
    req = urllib.request.Request(BASE + path, method=method, headers={
        "Authorization": "Bearer " + key, "Accept": "application/json", "User-Agent": "python-urllib"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode() or "null"
            return r.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", default=".env")
    ap.add_argument("--task", required=True)
    ap.add_argument("--delete", action="store_true")
    ap.add_argument("--session", help="only sandboxes whose Harbor session id contains this text (one trial); not held by a hold file")
    a = ap.parse_args()
    if a.delete and not a.session and os.path.exists(f".daytona_sweep_hold_{a.task}"):
        print(f"hold file .daytona_sweep_hold_{a.task} is present: listing only, deleting nothing")
        a.delete = False
    key = None
    for line in open(a.env_file):
        if line.strip().startswith("DAYTONA_API_KEY="):
            key = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("DAYTONA_API_KEY is not set in " + a.env_file)
    status, body = call(key, "GET", "/sandbox")
    if status != 200:
        sys.exit(f"could not list sandboxes: http {status} {body}")
    items = body.get("items", body) if isinstance(body, dict) else body
    mine = [s for s in items if (s.get("labels") or {}).get("harbor.environment_name") == a.task]
    if a.session:
        mine = [s for s in mine if a.session in ((s.get("labels") or {}).get("harbor.session_id") or "")]
    print(f"{len(items)} sandbox(es) in the account, {len(mine)} for task {a.task}")
    failed = 0
    for s in mine:
        line = f"  state {s.get('state')} | created {s.get('createdAt')} | session {(s.get('labels') or {}).get('harbor.session_id')}"
        if a.delete:
            st, _ = call(key, "DELETE", "/sandbox/" + s["id"])
            line += f" | delete -> http {st}"
            failed += st not in (200, 202, 204)
        print(line)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
