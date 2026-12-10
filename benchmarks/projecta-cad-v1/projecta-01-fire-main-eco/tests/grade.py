#!/usr/bin/env python3
"""Deterministic verifier for loaddata/projecta-01-fire-main-eco."""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
import ezdxf

ORIG_DXF = Path("/workspace/drawings/site-water_original-approved_2020-01.dxf")
REV_DXF = Path("/workspace/output/site-water_revised.dxf")
ECO_JSON = Path("/workspace/output/eco_summary.json")

REWARD_DIR = Path(os.environ.get("REWARD_DIR", "/logs/verifier"))
REWARD_JSON = REWARD_DIR / "reward.json"
DETAIL_JSON = REWARD_DIR / "reward_detail.json"

EXPECTED_FIRE_HANDLES = {
    "2E043", "32863", "32864", "32866", "32869", "3286A",
    "39927", "39929", "3992B", "39932", "39935",
}
EXPECTED_DOMESTIC_HANDLE = "2BE62"
EXPECTED_ITEM7_HANDLE = "4B9BF"
EXPECTED_FROZEN_LAYER = "管道-1.2室内给水-标注"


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


def text_of(e) -> str:
    return e.dxf.text if e.dxftype() == "TEXT" else e.plain_text()


def pipe_signature(doc) -> tuple[int, float]:
    """Deterministic count and coordinate sum of all LINE/LWPOLYLINE on 管道* layers."""
    count = 0
    acc = 0.0
    for e in doc.modelspace():
        if not e.dxf.layer.startswith("管道"):
            continue
        t = e.dxftype()
        if t == "LINE":
            count += 1
            acc += round(e.dxf.start.x, 1) + round(e.dxf.start.y, 1) + round(e.dxf.end.x, 1) + round(e.dxf.end.y, 1)
        elif t == "LWPOLYLINE":
            count += 1
            for pt in e.get_points():
                acc += round(pt[0], 1) + round(pt[1], 1)
    return count, round(acc, 1)


def main() -> int:
    gates = {
        "gate_dxf_valid": 0,
        "gate_item6_fire_main_dn150": 0,
        "gate_item6_non_fire_dn200_preserved": 0,
        "gate_item7_pipe_material_note": 0,
        "gate_collateral_damage_zero": 0,
        "gate_eco_summary_json": 0,
    }
    detail: dict = {}

    if not REV_DXF.exists():
        detail["error"] = f"Missing revised DXF: {REV_DXF}"
        write_outputs(0.0, gates, detail)
        print(detail["error"])
        return 0

    try:
        orig_doc = ezdxf.readfile(str(ORIG_DXF))
        rev_doc = ezdxf.readfile(str(REV_DXF))
    except Exception as exc:
        detail["error"] = f"Failed to parse DXF: {exc}"
        write_outputs(0.0, gates, detail)
        print(detail["error"])
        return 0

    orig_msp = orig_doc.modelspace()
    rev_msp = rev_doc.modelspace()

    # Gate 1: Valid DXF preserving entity baseline
    if len(rev_msp) >= len(orig_msp):
        gates["gate_dxf_valid"] = 1
    detail["dxf_entity_counts"] = {"orig": len(orig_msp), "rev": len(rev_msp)}

    # Index original and revised texts by handle and list
    orig_texts = {}
    for e in orig_msp:
        if e.dxftype() in ("TEXT", "MTEXT"):
            orig_texts[e.dxf.handle.upper()] = (
                e.dxftype(),
                e.dxf.layer,
                (e.dxf.insert.x, e.dxf.insert.y),
                text_of(e),
            )

    rev_texts = {}
    rev_text_list = []
    for e in rev_msp:
        if e.dxftype() in ("TEXT", "MTEXT"):
            h = e.dxf.handle.upper()
            rec = (e.dxftype(), e.dxf.layer, (e.dxf.insert.x, e.dxf.insert.y), text_of(e), h)
            rev_texts[h] = rec
            rev_text_list.append(rec)

    # Gate 2: All 11 fire-main DN200 labels updated to DN150
    fire_updated = []
    fire_missing = []
    for h in sorted(EXPECTED_FIRE_HANDLES):
        _, orig_layer, (ox, oy), _ = orig_texts[h]
        matched = False
        if h in rev_texts:
            _, rlay, (rx, ry), rtxt, _ = rev_texts[h]
            if rlay == orig_layer and "DN150" in rtxt and "DN200" not in rtxt and math.hypot(rx - ox, ry - oy) <= 500.0:
                matched = True
        if not matched:
            # Allow recreated text entity at same location on same layer
            for _, rlay, (rx, ry), rtxt, _ in rev_text_list:
                if rlay == orig_layer and "DN150" in rtxt and "DN200" not in rtxt and math.hypot(rx - ox, ry - oy) <= 500.0:
                    matched = True
                    break
        if matched:
            fire_updated.append(h)
        else:
            fire_missing.append(h)

    if len(fire_updated) == len(EXPECTED_FIRE_HANDLES):
        gates["gate_item6_fire_main_dn150"] = 1
    detail["item6_fire_main"] = {
        "updated_count": len(fire_updated),
        "expected_count": len(EXPECTED_FIRE_HANDLES),
        "missing_handles": fire_missing,
    }

    # Gate 3: All 32 non-fire-main DN200 entities preserved untouched
    orig_non_fire_dn200 = {
        h: rec for h, rec in orig_texts.items()
        if "DN200" in rec[3] and h not in EXPECTED_FIRE_HANDLES
    }
    corrupted_dn200 = []
    for h, (_, orig_layer, (ox, oy), orig_txt) in orig_non_fire_dn200.items():
        ok = False
        if h in rev_texts:
            _, rlay, (rx, ry), rtxt, _ = rev_texts[h]
            if rlay == orig_layer and rtxt == orig_txt and math.hypot(rx - ox, ry - oy) <= 1.0:
                ok = True
        if not ok:
            corrupted_dn200.append({"handle": h, "layer": orig_layer, "orig_text": orig_txt})

    if not corrupted_dn200 and len(orig_non_fire_dn200) == 32:
        gates["gate_item6_non_fire_dn200_preserved"] = 1
    detail["item6_non_fire_preserved"] = {
        "expected_preserved": len(orig_non_fire_dn200),
        "corrupted_count": len(corrupted_dn200),
        "corrupted_samples": corrupted_dn200[:10],
        "domestic_2BE62_ok": EXPECTED_DOMESTIC_HANDLE not in {c["handle"] for c in corrupted_dn200},
    }

    # Gate 4: Item 7 section 6.1.1 pipe material update (Convention A in-place OR Convention B callout)
    _, _, (ix, iy), orig_item7_txt = orig_texts[EXPECTED_ITEM7_HANDLE]
    item7_ok = False
    item7_mode = "none"

    if EXPECTED_ITEM7_HANDLE in rev_texts:
        _, _, _, rev_item7_txt, _ = rev_texts[EXPECTED_ITEM7_HANDLE]
        # Convention A: in-place edit replacing 球墨铸铁管 with 钢丝网骨架...
        if "钢丝网骨架" in rev_item7_txt and "球墨铸铁" not in rev_item7_txt:
            item7_ok = True
            item7_mode = "in_place"
        elif rev_item7_txt == orig_item7_txt:
            # Convention B: adjacent callout within 25,000 units citing steel-wire-mesh + fire pipe / review item 7
            nearby_new = []
            for _, _, (rx, ry), rtxt, rh in rev_text_list:
                if rh in orig_texts:
                    continue
                if math.hypot(rx - ix, ry - iy) <= 25000.0:
                    nearby_new.append(rtxt)
            combined = " ".join(nearby_new)
            has_material = ("钢丝网骨架" in combined)
            has_context = any(k in combined for k in ("室外消防给水管", "第7条", "Item 7", "6.1.1", "会审"))
            if has_material and has_context:
                item7_ok = True
                item7_mode = "callout"

    # Also ensure 6.1.1 line 1 (4B9BE) and 6.1.2 (4B9E0) are untouched
    adj_ok = True
    for guard_h in ("4B9BE", "4B9E0"):
        if guard_h not in rev_texts or rev_texts[guard_h][3] != orig_texts[guard_h][3]:
            adj_ok = False

    if item7_ok and adj_ok:
        gates["gate_item7_pipe_material_note"] = 1
    detail["item7_note"] = {"ok": item7_ok, "adjacent_notes_ok": adj_ok, "detected_mode": item7_mode}

    # Gate 5: Zero collateral damage across all untouched texts, layers, and pipe geometry
    orig_layers = {l.dxf.name for l in orig_doc.layers}
    rev_layers = {l.dxf.name for l in rev_doc.layers}
    missing_layers = sorted(orig_layers - rev_layers)
    frozen_still_frozen = (
        EXPECTED_FROZEN_LAYER in rev_doc.layers
        and rev_doc.layers.get(EXPECTED_FROZEN_LAYER).is_frozen()
    )

    allowed_mutated = set(EXPECTED_FIRE_HANDLES) | {EXPECTED_ITEM7_HANDLE}
    collateral_texts = []
    for h, (_, orig_layer, (ox, oy), orig_txt) in orig_texts.items():
        if h in allowed_mutated:
            continue
        if h not in rev_texts:
            collateral_texts.append({"handle": h, "reason": "deleted", "layer": orig_layer})
            continue
        _, rlay, (rx, ry), rtxt, _ = rev_texts[h]
        if rlay != orig_layer or rtxt != orig_txt or math.hypot(rx - ox, ry - oy) > 1.0:
            collateral_texts.append({"handle": h, "reason": "mutated", "layer": orig_layer})

    orig_pipes = pipe_signature(orig_doc)
    rev_pipes = pipe_signature(rev_doc)
    pipes_ok = bool(orig_pipes[0] == rev_pipes[0] and abs(orig_pipes[1] - rev_pipes[1]) <= 1.0)

    if not missing_layers and frozen_still_frozen and not collateral_texts and pipes_ok:
        gates["gate_collateral_damage_zero"] = 1
    detail["collateral_damage"] = {
        "missing_layers": missing_layers[:10],
        "frozen_layer_preserved": bool(frozen_still_frozen),
        "collateral_text_count": len(collateral_texts),
        "collateral_text_samples": collateral_texts[:10],
        "pipes_preserved": pipes_ok,
        "orig_pipe_sig": [int(orig_pipes[0]), float(orig_pipes[1])],
        "rev_pipe_sig": [int(rev_pipes[0]), float(rev_pipes[1])],
    }

    # Gate 6: Structured eco_summary.json
    eco_errors = []
    if not ECO_JSON.exists():
        eco_errors.append(f"Missing {ECO_JSON}")
    else:
        try:
            eco = json.loads(ECO_JSON.read_text(encoding="utf-8"))
        except Exception as exc:
            eco = {}
            eco_errors.append(f"Invalid JSON: {exc}")

        if eco:
            i6 = eco.get("item_6") or {}
            if str(i6.get("rfi_ref", "")).strip().upper() != "PRJA-2021-001":
                eco_errors.append("item_6.rfi_ref != PRJA-2021-001")
            if int(i6.get("review_item", -1)) != 6:
                eco_errors.append("item_6.review_item != 6")
            if str(i6.get("from_value", "")).strip().upper() != "DN200":
                eco_errors.append("item_6.from_value != DN200")
            if str(i6.get("to_value", "")).strip().upper() != "DN150":
                eco_errors.append("item_6.to_value != DN150")
            if int(i6.get("updated_count", -1)) != 11:
                eco_errors.append(f"item_6.updated_count={i6.get('updated_count')} != 11")
            got_handles = {str(h).strip().upper() for h in (i6.get("updated_handles") or [])}
            if got_handles != EXPECTED_FIRE_HANDLES:
                eco_errors.append(
                    f"item_6.updated_handles mismatch: missing={sorted(EXPECTED_FIRE_HANDLES - got_handles)}, extra={sorted(got_handles - EXPECTED_FIRE_HANDLES)}"
                )

            i7 = eco.get("item_7") or {}
            if str(i7.get("rfi_ref", "")).strip().upper() != "PRJA-2021-002":
                eco_errors.append("item_7.rfi_ref != PRJA-2021-002")
            if int(i7.get("review_item", -1)) != 7:
                eco_errors.append("item_7.review_item != 7")
            if str(i7.get("target_handle", "")).strip().upper() != EXPECTED_ITEM7_HANDLE:
                eco_errors.append(f"item_7.target_handle={i7.get('target_handle')} != {EXPECTED_ITEM7_HANDLE}")
            fm = str(i7.get("from_material", "")).lower()
            tm = str(i7.get("to_material", "")).lower()
            if not ("球墨铸铁" in fm or "ductile" in fm):
                eco_errors.append("item_7.from_material missing ductile iron / 球墨铸铁")
            if not ("钢丝网骨架" in tm or "wire" in tm or "mesh" in tm):
                eco_errors.append("item_7.to_material missing steel-wire-mesh / 钢丝网骨架")

            pres = eco.get("preserved_dn200") or {}
            if str(pres.get("same_layer_domestic_handle", "")).strip().upper() != EXPECTED_DOMESTIC_HANDLE:
                eco_errors.append(f"preserved_dn200.same_layer_domestic_handle != {EXPECTED_DOMESTIC_HANDLE}")
            if int(pres.get("frozen_layer_count", -1)) != 25:
                eco_errors.append(f"preserved_dn200.frozen_layer_count={pres.get('frozen_layer_count')} != 25")
            if int(pres.get("other_active_non_fire_count", -1)) != 6:
                eco_errors.append(f"preserved_dn200.other_active_non_fire_count={pres.get('other_active_non_fire_count')} != 6")

            oos = eco.get("out_of_scope_rfi_items") or []
            oos_blob = json.dumps(oos, ensure_ascii=False).upper()
            if not (isinstance(oos, list) and len(oos) >= 1 and "PRJA-2021-002" in oos_blob and ("T1" in oos_blob or "8" in oos_blob)):
                eco_errors.append("out_of_scope_rfi_items must identify PRJA-2021-002 item 1 (T1 / 水施-T101 / Review Item 8)")

    if not eco_errors:
        gates["gate_eco_summary_json"] = 1
    detail["eco_summary"] = {"ok": not eco_errors, "errors": eco_errors}

    all_passed = all(v == 1 for v in gates.values())
    reward = 1.0 if all_passed else 0.0
    write_outputs(reward, gates, detail)
    print(json.dumps({"reward": reward, "gates": gates, "eco_errors": eco_errors}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
