#!/usr/bin/env python3
"""Deterministic behavioral / geometry / state verifier template."""
import argparse
import json
from pathlib import Path

def grade(answer_dir: Path) -> dict:
    out_file = answer_dir / "output.json"
    if not out_file.exists():
        return {"reward": 0.0, "passed": False, "reason": "missing_output"}

    try:
        data = json.loads(out_file.read_text())
    except Exception as e:
        return {"reward": 0.0, "passed": False, "reason": f"invalid_json: {e}"}

    # TODO: Replace with domain-specific behavioral/geometry/DB checks + collateral-damage checks.
    passed = bool(data.get("ok") is True)
    return {
        "reward": 1.0 if passed else 0.0,
        "passed": passed,
        "checks": {"example_check": passed},
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    result = grade(args.answer_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    numeric = {
        k: (int(v) if isinstance(v, bool) else v)
        for k, v in result.items()
        if isinstance(v, (bool, int, float))
    }
    args.out.write_text(json.dumps(numeric, indent=2))
    args.out.with_name(args.out.stem + "_detail.json").write_text(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
