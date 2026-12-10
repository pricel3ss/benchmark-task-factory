#!/usr/bin/env bash
set -euo pipefail
python3 - << 'PY'
import json, math
from pathlib import Path

def dms_to_rad(val_str):
    v = float(val_str)
    sign = -1 if v < 0 else 1
    v = abs(v)
    d = int(v)
    rem = (v - d) * 100.0
    m = int(rem + 1e-9)
    s = (rem - m) * 100.0
    return sign * math.radians(d + m / 60.0 + s / 3600.0)

coords = {}
occ, hi, bs, bs_az, bs_circle = None, 0.0, None, 0.0, 0.0
for ln in Path("/workspace/field_observations.txt").read_text().splitlines():
    if not ln.strip():
        continue
    if ln.startswith("6C "):
        parts = ln.split()
        coords[int(parts[1])] = (float(parts[2]), float(parts[3]), float(parts[4]))
    elif ln.startswith("1 "):
        if ln[1:20].strip():
            toks = ln.split()
            occ = int(toks[1])
            hi = float(toks[2])
            bs = int(toks[3])
            bs_circle = dms_to_rad(toks[5]) if len(toks) > 5 else 0.0
            if occ in coords and bs in coords:
                bs_az = math.atan2(coords[bs][1] - coords[occ][1], coords[bs][0] - coords[occ][0])
        else:
            toks = ln.split()
            hr, ha, sd, za, pt = float(toks[1]), dms_to_rad(toks[2]), float(toks[3]), dms_to_rad(toks[4]), int(toks[5])
            if occ in coords:
                az = bs_az + (ha - bs_circle)
                hd = sd * math.sin(za)
                vd = sd * math.cos(za)
                cr = 2.06e-8 * hd * hd
                coords[pt] = (
                    coords[occ][0] + hd * math.cos(az),
                    coords[occ][1] + hd * math.sin(az),
                    coords[occ][2] + hi + vd - hr + cr,
                )

targets = json.loads(Path("/workspace/target_points.json").read_text())["points"]
out = []
for row in targets:
    pt = int(row["point"])
    n, e, z = coords[pt]
    out.append({"point": pt, "northing": round(n, 6), "easting": round(e, 6), "elevation": round(z, 6)})

Path("/workspace/coordinates.json").write_text(json.dumps({"points": out}, indent=2))
Path("/workspace/report.json").write_text(json.dumps({"summary": "Reduced J-008 total-station observations with EC1 curvature/refraction."}, indent=2))
PY
