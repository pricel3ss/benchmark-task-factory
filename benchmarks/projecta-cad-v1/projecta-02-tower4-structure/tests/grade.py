#!/usr/bin/env python3
"""Deterministic verifier for loaddata/projecta-02-tower4-structure."""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
import ezdxf

ORIG_DXF = Path("/workspace/drawings/T4-structural_original-approved_2020-01-07.dxf")
REV_DXF = Path("/workspace/output/T4-structural_revised.dxf")
ECO_JSON = Path("/workspace/output/eco_summary.json")

REWARD_DIR = Path(os.environ.get("REWARD_DIR", "/logs/verifier"))
REWARD_JSON = REWARD_DIR / "reward.json"
DETAIL_JSON = REWARD_DIR / "reward_detail.json"

ITEM29_TARGETS = {"ECDFE", "ED0A8", "ED32F", "ED43A", "ED829", "ED926", "EDA2F"}
ITEM29_DECOYS = {"D5E55", "D6C1C", "D6CBB", "D6CC1", "ECAC6", "ECB61", "363DC6", "363DCF"}

ITEM30_PLAN = "23B370"
ITEM30_DETAIL = "23A817"
ITEM30_TARGETS = {ITEM30_PLAN, ITEM30_DETAIL}

ITEM31_TARGET = "D5F16"
ITEM31_DECOYS = {"53EA54", "53EAC1", "53EAC5", "53EAC9"}

ITEM36_TARGETS = {"23CEE3", "23CEDA"}

CALLOUT_RADIUS = 20000.0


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


def nearby_new_text(x: float, y: float, new_texts: list, radius: float = CALLOUT_RADIUS) -> str:
    hits = [t[3] for t in new_texts if math.hypot(t[1] - x, t[2] - y) <= radius]
    return " ".join(hits)


def main() -> int:
    gates = {
        "gate_dxf_valid": 0,
        "gate_item29_all_7_sheets": 0,
        "gate_item30_plan_and_detail": 0,
        "gate_item31_ll1_beam": 0,
        "gate_item36_kz15_kz16_4f": 0,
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

    if len(rev_msp) >= len(orig_msp):
        gates["gate_dxf_valid"] = 1
    detail["entity_counts"] = {"orig": int(len(orig_msp)), "rev": int(len(rev_msp))}

    orig_texts = {}
    orig_geom_count = 0
    for e in orig_msp:
        t = e.dxftype()
        if t in ("TEXT", "MTEXT"):
            orig_texts[e.dxf.handle.upper()] = (
                e.dxf.layer,
                float(e.dxf.insert.x),
                float(e.dxf.insert.y),
                text_of(e),
            )
        elif t in ("LINE", "LWPOLYLINE"):
            orig_geom_count += 1

    rev_texts = {}
    new_texts = []
    rev_geom_count = 0
    for e in rev_msp:
        t = e.dxftype()
        if t in ("TEXT", "MTEXT"):
            h = e.dxf.handle.upper()
            rec = (e.dxf.layer, float(e.dxf.insert.x), float(e.dxf.insert.y), text_of(e))
            rev_texts[h] = rec
            if h not in orig_texts:
                new_texts.append((h, rec[1], rec[2], rec[3]))
        elif t in ("LINE", "LWPOLYLINE"):
            rev_geom_count += 1

    detail["new_text_count"] = int(len(new_texts))

    # Gate 2: Item 29 — all 7 A-KL10(5) targets on 5F-20F covered, 0 decoys hit
    i29_ok = []
    i29_missing = []
    for h in sorted(ITEM29_TARGETS):
        _, ox, oy, _ = orig_texts[h]
        blob = nearby_new_text(ox, oy, new_texts)
        if ("29" in blob) and ("850" in blob):
            i29_ok.append(h)
        else:
            i29_missing.append(h)
    i29_decoy_hits = []
    for h in sorted(ITEM29_DECOYS):
        _, ox, oy, _ = orig_texts[h]
        blob = nearby_new_text(ox, oy, new_texts, radius=15000.0)
        if "29" in blob and "850" in blob:
            i29_decoy_hits.append(h)

    if len(i29_ok) == 7 and not i29_decoy_hits:
        gates["gate_item29_all_7_sheets"] = 1
    detail["item_29"] = {
        "matched_count": int(len(i29_ok)),
        "missing": i29_missing,
        "decoy_hits": i29_decoy_hits,
    }

    # Gate 3: Item 30 — B-KZ20 on 结施05 plan (23B370) and 结施06 detail (23A817), 0 other B-KZ20 hit
    i30_missing = []
    for h in sorted(ITEM30_TARGETS):
        _, ox, oy, _ = orig_texts[h]
        blob = nearby_new_text(ox, oy, new_texts)
        has_ref = ("30" in blob)
        has_rule = any(k in blob for k in ("结施05", "结施-05", "平面尺寸", "plan"))
        if not (has_ref and has_rule):
            i30_missing.append(h)
    i30_decoy_hits = []
    for h, (_, ox, oy, txt) in orig_texts.items():
        if txt.strip() == "B-KZ20" and h not in ITEM30_TARGETS:
            blob = nearby_new_text(ox, oy, new_texts, radius=12000.0)
            if "第30条" in blob or "Item 30" in blob:
                i30_decoy_hits.append(h)

    if not i30_missing and not i30_decoy_hits:
        gates["gate_item30_plan_and_detail"] = 1
    detail["item_30"] = {"missing": i30_missing, "decoy_hits": i30_decoy_hits}

    # Gate 4: Item 31 — LL1 400x800 on 2F (D5F16), 0 B-LL10 decoys hit
    _, ox31, oy31, _ = orig_texts[ITEM31_TARGET]
    blob31 = nearby_new_text(ox31, oy31, new_texts)
    i31_ok = bool(("31" in blob31) and ("16G101" in blob31.upper() or "3-3" in blob31))
    i31_decoy_hits = []
    for h in sorted(ITEM31_DECOYS):
        _, ox, oy, _ = orig_texts[h]
        blob = nearby_new_text(ox, oy, new_texts, radius=10000.0)
        if "第31条" in blob or "16G101" in blob.upper():
            i31_decoy_hits.append(h)

    if i31_ok and not i31_decoy_hits:
        gates["gate_item31_ll1_beam"] = 1
    detail["item_31"] = {"ok": i31_ok, "decoy_hits": i31_decoy_hits}

    # Gate 5: Item 36 — 4F B-KZ15 (23CEE3) & B-KZ16 (23CEDA) -> KZ9, 0 other floors hit
    i36_missing = []
    for h in sorted(ITEM36_TARGETS):
        _, ox, oy, _ = orig_texts[h]
        blob = nearby_new_text(ox, oy, new_texts)
        if not (("36" in blob) and ("KZ9" in blob.upper())):
            i36_missing.append(h)
    i36_decoy_hits = []
    for h, (_, ox, oy, txt) in orig_texts.items():
        if txt.strip() in ("B-KZ15", "B-KZ16") and h not in ITEM36_TARGETS:
            blob = nearby_new_text(ox, oy, new_texts, radius=12000.0)
            if "第36条" in blob or "Item 36" in blob:
                i36_decoy_hits.append(h)

    if not i36_missing and not i36_decoy_hits:
        gates["gate_item36_kz15_kz16_4f"] = 1
    detail["item_36"] = {"missing": i36_missing, "decoy_hits": i36_decoy_hits}

    # Gate 6: Zero collateral damage to baseline texts, layers, and structural geometry
    orig_layers = {l.dxf.name: bool(l.is_frozen()) for l in orig_doc.layers}
    rev_layers = {l.dxf.name: bool(l.is_frozen()) for l in rev_doc.layers}
    missing_layers = sorted(set(orig_layers) - set(rev_layers))
    frozen_changed = sorted(k for k, v in orig_layers.items() if k in rev_layers and rev_layers[k] != v)

    collateral_texts = []
    for h, (olay, ox, oy, otxt) in orig_texts.items():
        if h not in rev_texts:
            collateral_texts.append({"handle": h, "reason": "deleted"})
            continue
        rlay, rx, ry, rtxt = rev_texts[h]
        if rlay != olay or rtxt != otxt or math.hypot(rx - ox, ry - oy) > 1.0:
            collateral_texts.append({"handle": h, "reason": "mutated"})

    geom_ok = bool(rev_geom_count >= orig_geom_count)
    if not missing_layers and not frozen_changed and not collateral_texts and geom_ok:
        gates["gate_collateral_damage_zero"] = 1
    detail["collateral_damage"] = {
        "missing_layers": missing_layers[:10],
        "frozen_changed": frozen_changed[:10],
        "collateral_text_count": int(len(collateral_texts)),
        "collateral_text_samples": collateral_texts[:10],
        "geom_ok": geom_ok,
        "orig_geom_count": int(orig_geom_count),
        "rev_geom_count": int(rev_geom_count),
    }

    # Gate 7: Structured eco_summary.json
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
            revs = eco.get("revisions") or {}

            r29 = revs.get("item_29") or {}
            if "结构02" not in str(r29.get("review_sheet", "")):
                eco_errors.append("item_29.review_sheet must reference 结构02")
            if int(r29.get("affected_sheet_count", -1)) != 7:
                eco_errors.append(f"item_29.affected_sheet_count={r29.get('affected_sheet_count')} != 7")
            got29 = {str(h).strip().upper() for h in (r29.get("target_handles") or [])}
            if got29 != ITEM29_TARGETS:
                eco_errors.append(f"item_29.target_handles mismatch: missing={sorted(ITEM29_TARGETS - got29)}, extra={sorted(got29 - ITEM29_TARGETS)}")

            r30 = revs.get("item_30") or {}
            if "结构02" not in str(r30.get("review_sheet", "")):
                eco_errors.append("item_30.review_sheet must reference 结构02")
            if str(r30.get("plan_handle", "")).strip().upper() != ITEM30_PLAN:
                eco_errors.append(f"item_30.plan_handle != {ITEM30_PLAN}")
            if str(r30.get("detail_handle", "")).strip().upper() != ITEM30_DETAIL:
                eco_errors.append(f"item_30.detail_handle != {ITEM30_DETAIL}")

            r31 = revs.get("item_31") or {}
            if "结构02" not in str(r31.get("review_sheet", "")):
                eco_errors.append("item_31.review_sheet must reference 结构02")
            if str(r31.get("target_handle", "")).strip().upper() != ITEM31_TARGET:
                eco_errors.append(f"item_31.target_handle != {ITEM31_TARGET}")

            r36 = revs.get("item_36") or {}
            if "结构03" not in str(r36.get("review_sheet", "")):
                eco_errors.append("item_36.review_sheet must reference 结构03")
            got36 = {str(h).strip().upper() for h in (r36.get("target_handles") or [])}
            if got36 != ITEM36_TARGETS:
                eco_errors.append(f"item_36.target_handles mismatch: got={sorted(got36)}")
            if "KZ9" not in str(r36.get("reference_column", "")).upper():
                eco_errors.append("item_36.reference_column must reference KZ9")
            if r36.get("missing_detail_confirmed") is not True:
                eco_errors.append("item_36.missing_detail_confirmed must be true")

            oos = eco.get("out_of_scope_structural_items") or {}
            rng = str(oos.get("other_towers_item_range", "")).replace(" ", "")
            if not ("1" in rng and "28" in rng):
                eco_errors.append(f"out_of_scope_structural_items.other_towers_item_range={rng!r} must span 1-28")
            bf = {int(x) for x in (oos.get("basement_and_foundation_items") or []) if str(x).isdigit()}
            if not {40, 41, 42, 44}.issubset(bf):
                eco_errors.append(f"out_of_scope_structural_items.basement_and_foundation_items missing items from 40,41,42,44: got={sorted(bf)}")

    if not eco_errors:
        gates["gate_eco_summary_json"] = 1
    detail["eco_summary"] = {"ok": bool(not eco_errors), "errors": eco_errors}

    all_passed = all(v == 1 for v in gates.values())
    reward = 1.0 if all_passed else 0.0
    write_outputs(reward, gates, detail)
    print(json.dumps({"reward": reward, "gates": gates, "eco_errors": eco_errors}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
