#!/usr/bin/env python3
"""Deterministic helper + hard-gated rubric scorer for hybrid Harbor tasks."""
import argparse
import json
from pathlib import Path

def grade(answer_dir: Path) -> dict:
    deliv = answer_dir / "deliverable.json"
    if not deliv.exists():
        return {"reward": 0.0, "critical_gate_passed": False, "reason": "missing_deliverable"}
    try:
        data = json.loads(deliv.read_text())
    except Exception as e:
        return {"reward": 0.0, "critical_gate_passed": False, "reason": f"invalid_json: {e}"}

    # Replace with domain-specific numeric/structural checks.
    critical_ok = bool(data.get("ok") is True)
    return {
        "reward": 1.0 if critical_ok else 0.0,
        "critical_gate_passed": critical_ok,
        "checks": {"primary_deliverable": critical_ok},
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
