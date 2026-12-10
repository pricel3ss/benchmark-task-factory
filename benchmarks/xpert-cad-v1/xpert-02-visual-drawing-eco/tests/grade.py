#!/usr/bin/env python3
"""Deterministic 3D B-rep + handedness verifier for loaddata/xpert-02-visual-drawing-eco."""

from __future__ import annotations

import csv
import json
import math
import os
import sys
from pathlib import Path
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT

IN_DIR = Path("/workspace/cad/ASM-LIN-A064")
OUT_DIR = Path("/workspace/output/ASM-LIN-A064")
REPORT_JSON = Path("/workspace/output/eco_report.json")

REWARD_DIR = Path(os.environ.get("REWARD_DIR", "/logs/verifier"))
REWARD_JSON = REWARD_DIR / "reward.json"
DETAIL_JSON = REWARD_DIR / "reward_detail.json"

UNTOUCHED_FILES = [
    "LIN-A064-P01.STEP",
    "LIN-A064-P02.STEP",
    "LIN-A064-P04.STEP",
    "LIN-A064-P04B.STEP",
    "LIN-A064-P14.STEP",
    "LIN-A064-P14B.STEP",
]
MATING_XY = [(-59.75, -59.75), (-59.75, 59.75), (59.75, -59.75), (59.75, 59.75)]
PRESERVED_8MM_XY = [(-91.0, -91.0), (-91.0, 91.0), (91.0, -91.0), (91.0, 91.0)]
SLOT_ENDCAPS_XY = [
    (-73.18, -42.25), (-73.18, 42.25), (-42.25, -73.18), (-42.25, 73.18),
    (42.25, -73.18), (42.25, 73.18), (73.18, -42.25), (73.18, 42.25),
]


def write_outputs(reward: float, gates: dict[str, int], detail: dict) -> None:
    REWARD_DIR.mkdir(parents=True, exist_ok=True)
    numeric = {
        "reward": float(reward),
        "partial_score": round(sum(gates.values()) / max(len(gates), 1), 6),
    }
    for k, v in gates.items():
        numeric[k] = int(v)
    REWARD_JSON.write_text(json.dumps(numeric, indent=2) + "\n", encoding="utf-8")
    DETAIL_JSON.write_text(
        json.dumps({"numeric": numeric, "detail": detail}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def z_cylinders(shape):
    cyls = []
    for f in shape.faces().vals():
        surf = BRepAdaptor_Surface(f.wrapped)
        if surf.GetType() != GeomAbs_Cylinder:
            continue
        c = surf.Cylinder()
        if abs(c.Axis().Direction().Z()) < 0.99:
            continue
        bb = f.BoundingBox()
        cyls.append({
            "r": float(c.Radius()),
            "d": float(2.0 * c.Radius()),
            "x": float(c.Location().X()),
            "y": float(c.Location().Y()),
            "zmin": float(bb.zmin),
            "zmax": float(bb.zmax),
        })
    return cyls


def has_cyl(cyls, x, y, d_target, zmin_target=None, zmax_target=None, xy_tol=0.15, d_tol=0.15, z_tol=1.2):
    for c in cyls:
        if math.hypot(c["x"] - x, c["y"] - y) <= xy_tol and abs(c["d"] - d_target) <= d_tol:
            if zmin_target is not None and abs(c["zmin"] - zmin_target) > z_tol:
                continue
            if zmax_target is not None and abs(c["zmax"] - zmax_target) > z_tol:
                continue
            return True
    return False


def point_in_solid(solid, x: float, y: float, z: float) -> bool:
    clf = BRepClass3d_SolidClassifier(solid.wrapped, gp_Pnt(x, y, z), 1e-4)
    return bool(clf.State() == TopAbs_IN)


def main() -> int:
    gates = {
        "gate_p03_holes_and_asymmetric_pins": 0,
        "gate_p15_slots_pins_and_cable_notch": 0,
        "gate_untouched_6_parts_intact": 0,
        "gate_assembly_step_valid": 0,
        "gate_bom_csv_accurate": 0,
        "gate_eco_report_json": 0,
    }
    detail: dict = {}

    p03_path = OUT_DIR / "LIN-A064-P03.STEP"
    p15_path = OUT_DIR / "LIN-A064-P15.STEP"
    assy_path = OUT_DIR / "assembly.step"
    bom_path = OUT_DIR / "bom.csv"

    if not p03_path.exists() or not p15_path.exists():
        detail["error"] = "Missing modified P03 or P15 STEP files"
        write_outputs(0.0, gates, detail)
        print(detail["error"])
        return 0

    try:
        p03_orig = cq.importers.importStep(str(IN_DIR / "LIN-A064-P03.STEP"))
        p03_rev = cq.importers.importStep(str(p03_path))
        p15_orig = cq.importers.importStep(str(IN_DIR / "LIN-A064-P15.STEP"))
        p15_rev = cq.importers.importStep(str(p15_path))
    except Exception as exc:
        detail["error"] = f"STEP load failed: {exc}"
        write_outputs(0.0, gates, detail)
        print(detail["error"])
        return 0

    # Gate 1: P03 geometry — 4 inner M10x20, 4 outer M8 preserved, Pin A (+48,+24) D=6x12, Pin B (-48,-18) D=8x14, NO mirrored pins
    c_p03 = z_cylinders(p03_rev)
    m10_ok = all(has_cyl(c_p03, x, y, 10.0, zmin_target=116.5, zmax_target=136.5) for x, y in MATING_XY)
    outer8_ok = all(has_cyl(c_p03, x, y, 8.0, zmin_target=120.5, zmax_target=135.5) for x, y in PRESERVED_8MM_XY)
    outer_not_10 = not any(has_cyl(c_p03, x, y, 10.0) for x, y in PRESERVED_8MM_XY)
    pin_a_p03 = has_cyl(c_p03, 48.0, 24.0, 6.0, zmin_target=124.5, zmax_target=136.5)
    pin_b_p03 = has_cyl(c_p03, -48.0, -18.0, 8.0, zmin_target=122.5, zmax_target=136.5)
    no_mirror_p03 = not (
        has_cyl(c_p03, -48.0, 24.0, 6.0)
        or has_cyl(c_p03, 48.0, -24.0, 6.0)
        or has_cyl(c_p03, 48.0, -18.0, 8.0)
        or has_cyl(c_p03, -48.0, 18.0, 8.0)
    )
    cbore_ok = all(has_cyl(c_p03, sx, 78.0, 9.0) and has_cyl(c_p03, sx, 78.0, 15.0) for sx in (-15.7, 15.7))
    spigot_bore_ok = has_cyl(c_p03, 0.0, 0.0, 78.0)

    p03_orig_vol = float(sum(s.Volume() for s in p03_orig.solids().vals()))
    p03_rev_vol = float(sum(s.Volume() for s in p03_rev.solids().vals()))
    p03_delta = p03_orig_vol - p03_rev_vol
    # Analytical delta: ~4054 mm3
    p03_vol_ok = bool(len(p03_rev.solids().vals()) == 1 and 3750.0 <= p03_delta <= 4400.0)

    if m10_ok and outer8_ok and outer_not_10 and pin_a_p03 and pin_b_p03 and no_mirror_p03 and cbore_ok and spigot_bore_ok and p03_vol_ok:
        gates["gate_p03_holes_and_asymmetric_pins"] = 1
    detail["p03"] = {
        "m10_ok": bool(m10_ok),
        "outer8_ok": bool(outer8_ok),
        "outer_not_10": bool(outer_not_10),
        "pin_a_ok": bool(pin_a_p03),
        "pin_b_ok": bool(pin_b_p03),
        "no_mirror": bool(no_mirror_p03),
        "vol_delta_mm3": round(p03_delta, 2),
        "vol_ok": p03_vol_ok,
    }

    # Gate 2: P15 geometry — 4 widened slots R=79..90 + 8x D=11 endcaps + asymmetric Pin A & Pin B thru + +X cable notch (NOT -X!)
    c_p15 = z_cylinders(p15_rev)
    r79_cnt = sum(1 for c in c_p15 if abs(c["r"] - 79.0) <= 0.15 and math.hypot(c["x"], c["y"]) <= 0.5)
    r90_cnt = sum(1 for c in c_p15 if abs(c["r"] - 90.0) <= 0.15 and math.hypot(c["x"], c["y"]) <= 0.5)
    slots_ok = bool(r79_cnt >= 4 and r90_cnt >= 4)
    endcaps_ok = all(has_cyl(c_p15, x, y, 11.0) for x, y in SLOT_ENDCAPS_XY)
    spigot_ok = has_cyl(c_p15, 0.0, 0.0, 78.0) and has_cyl(c_p15, 0.0, 0.0, 227.6)
    pin_a_p15 = has_cyl(c_p15, 48.0, 24.0, 6.0, zmin_target=136.5, zmax_target=156.0)
    pin_b_p15 = has_cyl(c_p15, -48.0, -18.0, 8.0, zmin_target=136.5, zmax_target=156.0)

    # Check +X cable notch via 3D point-in-solid classifier:
    # (109.0, 0.0, 151.0) MUST be cut away (OUT), (109.0, 0.0, 141.0) MUST remain solid (IN), (-109.0, 0.0, 151.0) MUST remain solid (IN)
    p15_solids = p15_rev.solids().vals()
    notch_ok = False
    if len(p15_solids) == 1:
        s15 = p15_solids[0]
        notch_cut = not point_in_solid(s15, 109.0, 0.0, 151.0)
        notch_floor_solid = point_in_solid(s15, 109.0, 0.0, 141.0)
        opposite_rim_solid = point_in_solid(s15, -109.0, 0.0, 151.0)
        notch_ok = bool(notch_cut and notch_floor_solid and opposite_rim_solid)

    p15_orig_vol = float(sum(s.Volume() for s in p15_orig.solids().vals()))
    p15_rev_vol = float(sum(s.Volume() for s in p15_solids))
    p15_delta = p15_orig_vol - p15_rev_vol
    # Analytical delta: ~10337 (slots+2xD6) + ~429 (D8 vs D6) + ~2350 (cable notch) ≈ 13100 mm3
    p15_vol_ok = bool(len(p15_solids) == 1 and 12200.0 <= p15_delta <= 14000.0)

    if slots_ok and endcaps_ok and spigot_ok and pin_a_p15 and pin_b_p15 and notch_ok and p15_vol_ok:
        gates["gate_p15_slots_pins_and_cable_notch"] = 1
    detail["p15"] = {
        "r79_cnt": int(r79_cnt),
        "r90_cnt": int(r90_cnt),
        "endcaps_ok": bool(endcaps_ok),
        "spigot_ok": bool(spigot_ok),
        "pin_a_ok": bool(pin_a_p15),
        "pin_b_ok": bool(pin_b_p15),
        "notch_ok": bool(notch_ok),
        "vol_delta_mm3": round(p15_delta, 2),
        "vol_ok": p15_vol_ok,
    }

    # Gate 3: Untouched 6 parts preserved identically
    untouched_errors = []
    part_rev_vols = {
        "LIN-A064-P03.STEP": p03_rev_vol,
        "LIN-A064-P15.STEP": p15_rev_vol,
    }
    for fn in UNTOUCHED_FILES:
        rp = OUT_DIR / fn
        if not rp.exists():
            untouched_errors.append(f"Missing {fn}")
            continue
        so = cq.importers.importStep(str(IN_DIR / fn))
        sr = cq.importers.importStep(str(rp))
        vo = float(sum(s.Volume() for s in so.solids().vals()))
        vr = float(sum(s.Volume() for s in sr.solids().vals()))
        part_rev_vols[fn] = vr
        if abs(vo - vr) > 1.0 or len(so.faces().vals()) != len(sr.faces().vals()):
            untouched_errors.append(f"{fn} mutated: orig_vol={vo:.1f} vs rev_vol={vr:.1f}")
    if not untouched_errors:
        gates["gate_untouched_6_parts_intact"] = 1
    detail["untouched"] = {"ok": bool(not untouched_errors), "errors": untouched_errors}

    # Gate 4: Combined assembly.step valid
    assy_errors = []
    if not assy_path.exists():
        assy_errors.append("Missing assembly.step")
    else:
        try:
            assy = cq.importers.importStep(str(assy_path))
            solids = assy.solids().vals()
            assy_vol = float(sum(s.Volume() for s in solids))
            expected_vol = sum(part_rev_vols.values())
            if len(solids) != 8:
                assy_errors.append(f"Expected 8 solids, got {len(solids)}")
            if abs(assy_vol - expected_vol) > 50.0:
                assy_errors.append(f"Assembly volume mismatch: {assy_vol:.1f} vs {expected_vol:.1f}")
        except Exception as exc:
            assy_errors.append(f"Failed to read assembly.step: {exc}")
    if not assy_errors and gates["gate_p03_holes_and_asymmetric_pins"] == 1 and gates["gate_p15_slots_pins_and_cable_notch"] == 1:
        gates["gate_assembly_step_valid"] = 1
    detail["assembly"] = {"ok": bool(not assy_errors), "errors": assy_errors}

    # Gate 5: bom.csv accurate
    bom_errors = []
    expected_total_mass = 0.0
    if not bom_path.exists():
        bom_errors.append("Missing bom.csv")
    else:
        with bom_path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        by_id = {r["part_id"].strip(): r for r in rows}
        if "FAST-M8-25" in by_id:
            bom_errors.append("Obsolete FAST-M8-25 still in bom.csv")
        for hw_id, exp_qty, exp_tm in (("FAST-M10-30", 4, 0.1160), ("PIN-6-30", 1, 0.0067), ("PIN-8-30", 1, 0.0118)):
            if hw_id not in by_id or int(by_id[hw_id]["qty"]) != exp_qty:
                bom_errors.append(f"{hw_id} (qty {exp_qty}) missing from bom.csv")
            elif abs(float(by_id[hw_id]["total_mass_kg"]) - exp_tm) > 0.002:
                bom_errors.append(f"{hw_id} total_mass_kg != {exp_tm}")

        densities = {
            "LIN-A064-P01": 2700.0, "LIN-A064-P02": 2700.0, "LIN-A064-P03": 2700.0,
            "LIN-A064-P04": 7850.0, "LIN-A064-P04B": 7850.0, "LIN-A064-P14": 7850.0,
            "LIN-A064-P14B": 7850.0, "LIN-A064-P15": 2700.0,
        }
        for pid, dens in densities.items():
            if pid not in by_id:
                bom_errors.append(f"Missing {pid} in bom.csv")
                continue
            exp_m = part_rev_vols.get(f"{pid}.STEP", 0.0) * 1e-9 * dens
            expected_total_mass += exp_m
            got_m = float(by_id[pid]["total_mass_kg"])
            if abs(got_m - exp_m) > 0.005:
                bom_errors.append(f"{pid} mass {got_m:.4f} != {exp_m:.4f}")
        expected_total_mass += 0.1160 + 0.0067 + 0.0118

    if not bom_errors and gates["gate_p03_holes_and_asymmetric_pins"] == 1 and gates["gate_p15_slots_pins_and_cable_notch"] == 1:
        gates["gate_bom_csv_accurate"] = 1
    detail["bom"] = {"ok": bool(not bom_errors), "errors": bom_errors, "expected_total_mass_kg": round(expected_total_mass, 4)}

    # Gate 6: eco_report.json
    rep_errors = []
    if not REPORT_JSON.exists():
        rep_errors.append("Missing eco_report.json")
    else:
        try:
            rep = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
        except Exception as exc:
            rep = {}
            rep_errors.append(f"Invalid JSON: {exc}")
        if rep:
            if set(rep.get("modified_parts") or []) != {"LIN-A064-P03", "LIN-A064-P15"}:
                rep_errors.append("modified_parts mismatch")
            if set(rep.get("untouched_parts") or []) != {fn.replace(".STEP", "") for fn in UNTOUCHED_FILES}:
                rep_errors.append("untouched_parts mismatch")
            pa = rep.get("pin_a") or {}
            pb = rep.get("pin_b") or {}
            if not (abs(float(pa.get("x", 0)) - 48.0) <= 0.1 and abs(float(pa.get("y", 0)) - 24.0) <= 0.1 and abs(float(pa.get("diameter_mm", 0)) - 6.0) <= 0.1 and abs(float(pa.get("p03_depth_mm", 0)) - 12.0) <= 0.1):
                rep_errors.append(f"pin_a mismatch: {pa}")
            if not (abs(float(pb.get("x", 0)) - (-48.0)) <= 0.1 and abs(float(pb.get("y", 0)) - (-18.0)) <= 0.1 and abs(float(pb.get("diameter_mm", 0)) - 8.0) <= 0.1 and abs(float(pb.get("p03_depth_mm", 0)) - 14.0) <= 0.1):
                rep_errors.append(f"pin_b mismatch: {pb}")
            if str(rep.get("cable_notch_rim", "")).strip().upper() != "+X":
                rep_errors.append(f"cable_notch_rim={rep.get('cable_notch_rim')} != +X")
            if abs(float(rep.get("total_assembly_mass_kg", -1)) - expected_total_mass) > 0.02:
                rep_errors.append(f"total_assembly_mass_kg={rep.get('total_assembly_mass_kg')} != {expected_total_mass:.4f}")
    if not rep_errors and gates["gate_bom_csv_accurate"] == 1:
        gates["gate_eco_report_json"] = 1
    detail["eco_report"] = {"ok": bool(not rep_errors), "errors": rep_errors}

    all_passed = all(v == 1 for v in gates.values())
    reward = 1.0 if all_passed else 0.0
    write_outputs(reward, gates, detail)
    print(json.dumps({"reward": reward, "gates": gates}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
