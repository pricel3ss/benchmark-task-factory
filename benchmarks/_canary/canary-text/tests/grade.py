#!/usr/bin/env python3
import argparse, json
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--answer-dir", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
args = ap.parse_args()
p = args.answer_dir / "answer.txt"
got = p.read_text(encoding="utf-8").strip() if p.is_file() else ""
ok = int(got == "CANARY-TEXT-8319")
args.out.parent.mkdir(parents=True, exist_ok=True)
args.out.write_text(json.dumps({"reward": float(ok), "passed": ok}, indent=2))
