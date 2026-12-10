#!/usr/bin/env python3
import argparse
import json
import math
from pathlib import Path

H_TOL_FT = 0.02   # ~6 mm horizontal surveying tolerance
V_TOL_FT = 0.05   # ~15 mm vertical surveying tolerance

def grade(answer_dir: Path, gt_path: Path) -> dict:
    ans_path = answer_dir / "coordinates.json"
    if not ans_path.is_file():
        return {"reward": 0.0, "passed": 0, "partial": 0.0, "reason": "missing_coordinates_json"}
    try:
        ans = json.loads(ans_path.read_text(encoding="utf-8"))
    except Exception as e:
        return {"reward": 0.0, "passed": 0, "partial": 0.0, "reason": f"invalid_json: {e}"}

    pts = ans.get("points")
    if not isinstance(pts, list):
        return {"reward": 0.0, "passed": 0, "partial": 0.0, "reason": "points_not_list"}

    by_id = {}
    for row in pts:
        if isinstance(row, dict) and row.get("point") is not None:
            by_id[str(row["point"])] = row

    gt = json.loads(gt_path.read_text(encoding="utf-8"))["points"]
    total = len(gt)
    h_ok, v_ok, both_ok = 0, 0, 0
    failures = []

    for pid, exp in gt.items():
        got = by_id.get(pid)
        if not got:
            failures.append({"point": pid, "why": "missing"})
            continue
        try:
            gn, ge = float(got["northing"]), float(got["easting"])
            gz = float(got["elevation"]) if got.get("elevation") is not None else None
        except Exception:
            failures.append({"point": pid, "why": "non_numeric"})
            continue

        dh = math.hypot(gn - exp["northing"], ge - exp["easting"])
        hok = dh <= H_TOL_FT
        if exp["elevation"] is None:
            vok = True
            dz = 0.0
        elif gz is None:
            vok = False
            dz = float("inf")
        else:
            dz = abs(gz - exp["elevation"])
            vok = dz <= V_TOL_FT

        if hok:
            h_ok += 1
        if vok:
            v_ok += 1
        if hok and vok:
            both_ok += 1
        else:
            failures.append({"point": pid, "dh_ft": round(dh, 4), "dz_ft": round(dz, 4) if math.isfinite(dz) else None})

    exact_rate = both_ok / total if total else 0.0
    passed = int(both_ok == total)
    return {
        "reward": float(passed),
        "passed": passed,
        "partial": round(exact_rate, 4),
        "horizontal_pass_rate": round(h_ok / total, 4) if total else 0.0,
        "vertical_pass_rate": round(v_ok / total, 4) if total else 0.0,
        "matched": both_ok,
        "total": total,
        "sample_failures": failures[:20],
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--gt", type=Path, default=Path(__file__).resolve().parent / "ground_truth.json")
    args = ap.parse_args()

    result = grade(args.answer_dir, args.gt)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    numeric = {k: (int(v) if isinstance(v, bool) else v) for k, v in result.items() if isinstance(v, (bool, int, float))}
    args.out.write_text(json.dumps(numeric, indent=2), encoding="utf-8")
    args.out.with_name(args.out.stem + "_detail.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
