#!/usr/bin/env python3
"""Deterministic 3D B-rep & multi-body verifier for xpert-03-sheetmetal-pem-eco."""

import json
import math
from pathlib import Path
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.TopAbs import TopAbs_IN, TopAbs_ON
from OCP.gp import gp_Pnt

ORIG_STEP = Path("/workspace/cad/SM-01.STEP")
OUT_STEP = Path("/workspace/output/SM-01_RevB.STEP")
OUT_JSON = Path("/workspace/output/eco_summary.json")
LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

OUTER_STATIONS = [(170.0, 215.0), (170.0, 105.0), (330.0, 215.0), (330.0, 105.0)]
CENTER_STATION = (250.0, 160.0)
EXPECTED_CENTER_PEM_VOL = 51.832
EXPECTED_M4_PEM_VOL = math.pi * (4.0**2 - 2.0**2) * 1.5 + math.pi * (2.7**2 - 2.0**2) * 1.5  # 72.0524 mm^3
RHO_KG_PER_MM3 = 7.85e-6


def pt_in_solid(solid, x, y, z, tol=1e-3):
    clf = BRepClass3d_SolidClassifier(solid.wrapped, gp_Pnt(float(x), float(y), float(z)), tol)
    return clf.State() in (TopAbs_IN, TopAbs_ON)


def write_results(numeric, detail):
    (LOG_DIR / "reward.json").write_text(json.dumps(numeric, indent=2))
    (LOG_DIR / "reward_detail.json").write_text(json.dumps({"numeric": numeric, "detail": detail}, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{numeric['reward']}\n")
    print(json.dumps(numeric, indent=2))


def main():
    numeric = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_multibody_structure_and_validity": 0,
        "gate_untouched_center_pem_preserved": 0,
        "gate_four_outer_m4_pems_and_holes": 0,
        "gate_asymmetric_backwall_iec_cutout": 0,
        "gate_chassis_volume_and_vents_intact": 0,
        "gate_eco_summary_json": 0,
    }
    detail = {}

    if not OUT_STEP.exists():
        detail["fatal"] = f"Missing {OUT_STEP}"
        write_results(numeric, detail)
        return

    try:
        orig_shape = cq.importers.importStep(str(ORIG_STEP))
        orig_solids = sorted(orig_shape.solids().vals(), key=lambda s: s.Volume(), reverse=True)
        orig_chassis = orig_solids[0]
        orig_chassis_vol = float(orig_chassis.Volume())

        out_shape = cq.importers.importStep(str(OUT_STEP))
        out_solids = out_shape.solids().vals()
    except Exception as exc:
        detail["fatal"] = f"STEP import error: {exc}"
        write_results(numeric, detail)
        return

    # Gate 1: Exactly 6 valid solids & preserved overall bounding box
    g1_errors = []
    if len(out_solids) != 6:
        g1_errors.append(f"Expected 6 solids, got {len(out_solids)}")
    invalid_idx = [i for i, s in enumerate(out_solids) if not s.isValid()]
    if invalid_idx:
        g1_errors.append(f"Invalid solids at indices {invalid_idx}")

    solids_sorted = sorted(out_solids, key=lambda s: s.Volume(), reverse=True)
    chassis = solids_sorted[0]
    pems = solids_sorted[1:]
    bb = chassis.BoundingBox()
    if abs(bb.xlen - 430.0) > 0.5 or abs(bb.ylen - 324.8) > 0.5 or abs(bb.zlen - 84.0) > 0.5:
        g1_errors.append(f"Chassis bbox changed: ({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")

    g1_ok = len(g1_errors) == 0
    numeric["gate_multibody_structure_and_validity"] = int(g1_ok)
    detail["multibody_structure_and_validity"] = {
        "ok": bool(g1_ok),
        "solid_count": int(len(out_solids)),
        "errors": g1_errors,
    }

    # Gate 2: Untouched center M2.5 PEM nut at (250, 160) preserved intact
    g2_errors = []
    center_pem = None
    if pems:
        center_pem = min(pems, key=lambda s: math.hypot(s.BoundingBox().center.x - CENTER_STATION[0], s.BoundingBox().center.y - CENTER_STATION[1]))
        cx, cy = float(center_pem.BoundingBox().center.x), float(center_pem.BoundingBox().center.y)
        cvol = float(center_pem.Volume())
        if math.hypot(cx - CENTER_STATION[0], cy - CENTER_STATION[1]) > 0.5:
            g2_errors.append(f"Center PEM moved to ({cx:.2f}, {cy:.2f})")
        if abs(cvol - EXPECTED_CENTER_PEM_VOL) > 0.5:
            g2_errors.append(f"Center PEM volume modified: {cvol:.3f} vs {EXPECTED_CENTER_PEM_VOL:.3f} mm^3")
        # Bore must remain M2.5 (void at r=0.5, solid at r=1.8 in Z=-0.75)
        if pt_in_solid(center_pem, CENTER_STATION[0], CENTER_STATION[1], -0.75):
            g2_errors.append("Center PEM bore plugged")
        if not pt_in_solid(center_pem, CENTER_STATION[0] + 1.8, CENTER_STATION[1], -0.75):
            g2_errors.append("Center PEM bore enlarged (no longer M2.5)")
    else:
        g2_errors.append("No PEM solids found")

    g2_ok = len(g2_errors) == 0
    numeric["gate_untouched_center_pem_preserved"] = int(g2_ok)
    detail["untouched_center_pem_preserved"] = {
        "ok": bool(g2_ok),
        "volume_mm3": round(float(center_pem.Volume()), 3) if center_pem else 0.0,
        "errors": g2_errors,
    }

    # Gate 3: 4 outer M4 PEM nuts + enlarged DIA 5.40 chassis mounting holes
    g3_errors = []
    outer_pems = [s for s in pems if s is not center_pem]
    if len(outer_pems) != 4:
        g3_errors.append(f"Expected 4 outer PEM solids, got {len(outer_pems)}")
    else:
        for sx, sy in OUTER_STATIONS:
            # Find matching PEM solid
            cand = min(outer_pems, key=lambda s: math.hypot(s.BoundingBox().center.x - sx, s.BoundingBox().center.y - sy))
            d = math.hypot(cand.BoundingBox().center.x - sx, cand.BoundingBox().center.y - sy)
            pvol = float(cand.Volume())
            if d > 0.5:
                g3_errors.append(f"Missing M4 PEM at ({sx}, {sy}) (nearest d={d:.2f} mm)")
                continue
            if abs(pvol - EXPECTED_M4_PEM_VOL) > 2.5:
                g3_errors.append(f"Outer PEM at ({sx},{sy}) volume={pvol:.2f} != {EXPECTED_M4_PEM_VOL:.2f} mm^3")
            # Check M4 bore (DIA 4.0 -> void at r=1.5, solid at r=2.35 in Z=+0.75, solid at r=3.4 in Z=-0.75)
            if pt_in_solid(cand, sx + 1.5, sy, 0.75) or pt_in_solid(cand, sx + 1.5, sy, -0.75):
                g3_errors.append(f"Outer PEM at ({sx},{sy}) bore < DIA 4.0")
            if not pt_in_solid(cand, sx + 2.35, sy, 0.75):
                g3_errors.append(f"Outer PEM at ({sx},{sy}) missing DIA 5.40 shank in Z=[0, 1.5]")
            if not pt_in_solid(cand, sx + 3.4, sy, -0.75):
                g3_errors.append(f"Outer PEM at ({sx},{sy}) missing DIA 8.00 head in Z=[-1.5, 0]")
            # Check chassis base-plate mounting hole enlarged to DIA 5.40 (void at r=2.4, solid at r=3.2 in Z=0.6)
            if pt_in_solid(chassis, sx + 2.4, sy, 0.6):
                g3_errors.append(f"Chassis hole at ({sx},{sy}) not enlarged to DIA 5.40")
            if not pt_in_solid(chassis, sx + 3.2, sy, 0.6):
                g3_errors.append(f"Chassis hole at ({sx},{sy}) oversized (> DIA 6.4)")

    g3_ok = len(g3_errors) == 0
    numeric["gate_four_outer_m4_pems_and_holes"] = int(g3_ok)
    detail["four_outer_m4_pems_and_holes"] = {
        "ok": bool(g3_ok),
        "errors": g3_errors,
    }

    # Gate 4: Asymmetric +Y back-wall IEC C14 cutout + 2x M3 holes + 1x ground lug hole (and -Y front wall + mirrored X intact!)
    g4_errors = []
    Y_BACK = 321.8
    Y_FRONT = -1.8
    # Void inside IEC C14 (215, 20), 27.5 x 19.5
    for dx, dz in [(0, 0), (-12.0, -8.0), (12.0, -8.0), (-12.0, 8.0), (12.0, 8.0)]:
        if pt_in_solid(chassis, 215.0 + dx, Y_BACK, 20.0 + dz):
            g4_errors.append(f"+Y back wall NOT cut at IEC C14 interior ({215.0+dx}, {20.0+dz})")
    # Solid just outside IEC C14
    for dx, dz in [(0, 12.0), (0, -12.0), (-16.0, 6.0), (16.0, 6.0)]:
        if not pt_in_solid(chassis, 215.0 + dx, Y_BACK, 20.0 + dz):
            g4_errors.append(f"+Y back wall over-cut outside IEC C14 at ({215.0+dx}, {20.0+dz})")
    # 2x M3 holes DIA 3.40 at (195, 20) and (235, 20)
    for hx in (195.0, 235.0):
        if pt_in_solid(chassis, hx, Y_BACK, 20.0) or pt_in_solid(chassis, hx + 1.3, Y_BACK, 20.0):
            g4_errors.append(f"+Y back wall missing DIA 3.40 M3 hole at ({hx}, 20.0)")
        if not pt_in_solid(chassis, hx, Y_BACK, 20.0 + 2.3):
            g4_errors.append(f"+Y back wall M3 hole oversized at ({hx}, 20.0)")
    # Asymmetric ground-lug hole DIA 4.20 at (255, 15)
    if pt_in_solid(chassis, 255.0, Y_BACK, 15.0) or pt_in_solid(chassis, 255.0 + 1.7, Y_BACK, 15.0):
        g4_errors.append("+Y back wall missing DIA 4.20 ground-lug hole at (255.0, 15.0)")
    if not pt_in_solid(chassis, 255.0, Y_BACK, 15.0 + 2.8):
        g4_errors.append("+Y back wall ground-lug hole oversized at (255.0, 15.0)")
    # Handedness / wrong-wall traps: any point solid on orig -Y front wall must stay SOLID, and mirrored -X ground lug (175, 15) must stay SOLID!
    for tx, tz in [(215.0, 20.0), (215.0, 30.0), (205.0, 25.0), (225.0, 25.0), (215.0, 12.0)]:
        if pt_in_solid(orig_chassis, tx, Y_FRONT, tz) and not pt_in_solid(chassis, tx, Y_FRONT, tz):
            g4_errors.append(f"WRONG WALL: -Y front wall was cut at ({tx}, {tz}) instead of +Y back wall!")
            break
    if not pt_in_solid(chassis, 175.0, Y_BACK, 15.0):
        g4_errors.append("MIRRORED GROUND LUG: +Y back wall cut on -X side (175, 15) instead of (255, 15)!")

    g4_ok = len(g4_errors) == 0
    numeric["gate_asymmetric_backwall_iec_cutout"] = int(g4_ok)
    detail["asymmetric_backwall_iec_cutout"] = {
        "ok": bool(g4_ok),
        "errors": g4_errors,
    }

    # Gate 5: Chassis volume matches analytical delta & -X vent slots (R=2.5) intact
    g5_errors = []
    delta_vol = (
        4.0 * math.pi * (2.70**2 - 1.25**2) * 1.2
        + 27.5 * 19.5 * 1.2
        + 2.0 * math.pi * (1.70**2) * 1.2
        + math.pi * (2.10**2) * 1.2
    )
    expected_chassis_vol = orig_chassis_vol - delta_vol
    actual_chassis_vol = float(chassis.Volume())
    if abs(actual_chassis_vol - expected_chassis_vol) > 35.0:
        g5_errors.append(
            f"Chassis volume {actual_chassis_vol:.2f} != expected {expected_chassis_vol:.2f} mm^3 (diff={actual_chassis_vol - expected_chassis_vol:+.2f})"
        )
    vent_r25 = 0
    for f in chassis.Faces():
        surf = BRepAdaptor_Surface(f.wrapped)
        if surf.GetType() == GeomAbs_Cylinder and abs(surf.Cylinder().Radius() - 2.5) < 0.05:
            vent_r25 += 1
    if vent_r25 < 48:
        g5_errors.append(f"Ventilation slots damaged: found only {vent_r25} R=2.5 cylinders (expected >= 48)")

    g5_ok = len(g5_errors) == 0
    numeric["gate_chassis_volume_and_vents_intact"] = int(g5_ok)
    detail["chassis_volume_and_vents_intact"] = {
        "ok": bool(g5_ok),
        "actual_chassis_vol_mm3": round(actual_chassis_vol, 3),
        "expected_chassis_vol_mm3": round(expected_chassis_vol, 3),
        "vent_r25_cyls": int(vent_r25),
        "errors": g5_errors,
    }

    # Gate 6: eco_summary.json accuracy
    g6_errors = []
    if not OUT_JSON.exists():
        g6_errors.append(f"Missing {OUT_JSON}")
    else:
        try:
            rep = json.loads(OUT_JSON.read_text())
            if rep.get("solid_count") != 6:
                g6_errors.append(f"solid_count={rep.get('solid_count')} != 6")
            if abs(float(rep.get("chassis_volume_mm3", 0)) - actual_chassis_vol) > 50.0:
                g6_errors.append(f"chassis_volume_mm3 mismatch: {rep.get('chassis_volume_mm3')} vs {actual_chassis_vol:.2f}")
            if abs(float(rep.get("untouched_pem_volume_mm3", 0)) - EXPECTED_CENTER_PEM_VOL) > 1.0:
                g6_errors.append(f"untouched_pem_volume_mm3 mismatch: {rep.get('untouched_pem_volume_mm3')}")
            if abs(float(rep.get("upgraded_m4_pem_unit_volume_mm3", 0)) - EXPECTED_M4_PEM_VOL) > 2.5:
                g6_errors.append(f"upgraded_m4_pem_unit_volume_mm3 mismatch: {rep.get('upgraded_m4_pem_unit_volume_mm3')}")
            expected_total_vol = expected_chassis_vol + EXPECTED_CENTER_PEM_VOL + 4.0 * EXPECTED_M4_PEM_VOL
            if abs(float(rep.get("total_assembly_volume_mm3", 0)) - expected_total_vol) > 60.0:
                g6_errors.append(f"total_assembly_volume_mm3 mismatch: {rep.get('total_assembly_volume_mm3')} vs {expected_total_vol:.2f}")
            expected_mass = expected_total_vol * RHO_KG_PER_MM3
            if abs(float(rep.get("total_assembly_mass_kg", 0)) - expected_mass) > 0.005:
                g6_errors.append(f"total_assembly_mass_kg mismatch: {rep.get('total_assembly_mass_kg')} vs {expected_mass:.5f}")
            if str(rep.get("iec_cutout_wall", "")).strip().upper() != "+Y":
                g6_errors.append(f"iec_cutout_wall={rep.get('iec_cutout_wall')} != '+Y'")
            if rep.get("iec_cutout_center_xz") != [215.0, 20.0]:
                g6_errors.append(f"iec_cutout_center_xz={rep.get('iec_cutout_center_xz')} != [215.0, 20.0]")
            if rep.get("ground_lug_center_xz") != [255.0, 15.0]:
                g6_errors.append(f"ground_lug_center_xz={rep.get('ground_lug_center_xz')} != [255.0, 15.0]")
        except Exception as exc:
            g6_errors.append(f"JSON parse error: {exc}")

    g6_ok = len(g6_errors) == 0
    numeric["gate_eco_summary_json"] = int(g6_ok)
    detail["eco_summary_json"] = {
        "ok": bool(g6_ok),
        "errors": g6_errors,
    }

    gates = [
        numeric["gate_multibody_structure_and_validity"],
        numeric["gate_untouched_center_pem_preserved"],
        numeric["gate_four_outer_m4_pems_and_holes"],
        numeric["gate_asymmetric_backwall_iec_cutout"],
        numeric["gate_chassis_volume_and_vents_intact"],
        numeric["gate_eco_summary_json"],
    ]
    numeric["partial_score"] = round(sum(gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(g == 1 for g in gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
