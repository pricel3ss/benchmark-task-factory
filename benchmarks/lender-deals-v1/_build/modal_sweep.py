#!/usr/bin/env python3
"""List, and with --delete terminate, the live Modal sandboxes Harbor started for one task.

Why: stopping a Harbor run on this machine does not always stop its sandbox, and Harbor gives a Modal
sandbox a 24 hour lifetime. An agent left in one keeps calling the model, and that is paid for.

Harbor puts every sandbox in the Modal app `__harbor__` and tags it `harbor.session_id = <task>__<id>`.
This script matches on that tag, so it leaves other tasks' and other sessions' sandboxes alone, unless
they are running the same task.

Run it with Harbor's own Python, which has the Modal SDK (the token in ~/.modal.toml is used, never read here):
  ~/.local/share/uv/tools/harbor/bin/python -I -B modal_sweep.py --task charlotte-01-model-to-closing
  ~/.local/share/uv/tools/harbor/bin/python -I -B modal_sweep.py --task charlotte-01-model-to-closing --delete

A file named .modal_sweep_hold_<task> in the current folder turns --delete into a listing, for the
case where two runs of one task are live and only one is being closed.
"""
import argparse
import sys
from pathlib import Path

import modal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--app", default="__harbor__")
    ap.add_argument("--delete", action="store_true")
    a = ap.parse_args()

    try:
        app = modal.App.lookup(a.app, create_if_missing=False)
    except Exception as e:  # no such app means Harbor has never run on this workspace
        print(f"no Modal app named {a.app}: {type(e).__name__}")
        sys.exit(0)

    hold = Path(f".modal_sweep_hold_{a.task}")
    delete = a.delete and not hold.exists()
    if a.delete and hold.exists():
        print(f"{hold} exists: listing only")

    total = mine = failed = 0
    for sb in modal.Sandbox.list(app_id=app.app_id):
        total += 1
        try:
            session = (sb.get_tags() or {}).get("harbor.session_id", "")
        except Exception as e:
            session = f"(tags unreadable: {type(e).__name__})"
        if not session.startswith(a.task + "__"):
            continue
        mine += 1
        line = f"  session {session}"
        if delete:
            try:
                sb.terminate()
                line += " | terminated"
            except Exception as e:
                failed += 1
                line += f" | terminate failed: {type(e).__name__} {e}"
        print(line)
    print(f"{total} live sandbox(es) in app {a.app}, {mine} for task {a.task}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
