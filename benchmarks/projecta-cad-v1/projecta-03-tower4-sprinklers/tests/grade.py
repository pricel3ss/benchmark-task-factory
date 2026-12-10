#!/usr/bin/env python3
"""Deterministic geometric & topological verifier for projecta-03-tower4-sprinklers."""

import json
import math
from collections import Counter
from pathlib import Path
import ezdxf

ORIG_DXF = Path("/workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf")
OUT_DXF = Path("/workspace/output/T4-sprinkler_revised.dxf")
OUT_JSON = Path("/workspace/output/sprinkler_revision_report.json")
LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Expected CAD conventions derived from T4-sprinkler_original-approved_2020-04.dxf
EXPECTED_BLOCK = "$TwtSys$00000125"
EXPECTED_HEAD_LAYER = "$TD_AUDIT_GENERATED_(61C00)"
EXPECTED_PIPE_LAYER = "$TD_AUDIT_GENERATED_(61BFE)"
EXPECTED_TEXT_LAYER = "$TD_AUDIT_GENERATED_(30CE7)"

# Converted bay geometry (+8000 mm along X from adjacent shop bay; accepts both dY=0 and as-built dY=+50 mm)
EXPECTED_COLS_X = [-86742.8, -83842.8, -81242.8]
EXPECTED_ROWS_Y = [57176.0, 60376.0, 63576.0, 66776.0, 69976.0]
BAY_XMIN, BAY_XMAX = -87300.0, -80700.0
BAY_YMIN, BAY_YMAX = 56600.0, 70600.0
HEADER_TIE_XY = (-92842.8, 64376.1)
SUBMAIN_X = -84842.8
PF_SHAFT_XMAX = -87000.0
PF_SHAFT_YMIN = 68500.0


def pt_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def seg_seg_dist(a, b):
    (x1, y1), (x2, y2) = a
    (x3, y3), (x4, y4) = b
    # Quick bounding-box reject
    if max(x1, x2) + 300 < min(x3, x4) or max(x3, x4) + 300 < min(x1, x2):
        return 1e9
    if max(y1, y2) + 300 < min(y3, y4) or max(y3, y4) + 300 < min(y1, y2):
        return 1e9
    # Check intersection
    def ccw(ax, ay, bx, by, cx, cy):
        return (cy - ay) * (bx - ax) > (by - ay) * (cx - ax)
    if (ccw(x1, y1, x3, y3, x4, y4) != ccw(x2, y2, x3, y3, x4, y4)) and (
        ccw(x1, y1, x2, y2, x3, y3) != ccw(x1, y1, x2, y2, x4, y4)
    ):
        return 0.0
    return min(
        pt_seg_dist(x1, y1, x3, y3, x4, y4),
        pt_seg_dist(x2, y2, x3, y3, x4, y4),
        pt_seg_dist(x3, y3, x1, y1, x2, y2),
        pt_seg_dist(x4, y4, x1, y1, x2, y2),
    )


def entity_sig(e):
    dt = e.dxftype()
    layer = str(e.dxf.layer)
    if dt == "INSERT":
        p = e.dxf.insert
        return (dt, layer, str(e.dxf.name), round(float(p.x), 1), round(float(p.y), 1))
    if dt in ("TEXT", "MTEXT"):
        p = e.dxf.insert
        txt = str(e.dxf.text if dt == "TEXT" else e.text)
        return (dt, layer, round(float(p.x), 1), round(float(p.y), 1), txt)
    if dt == "LINE":
        s, t = e.dxf.start, e.dxf.end
        return (dt, layer, round(float(s.x), 1), round(float(s.y), 1), round(float(t.x), 1), round(float(t.y), 1))
    if dt == "LWPOLYLINE":
        pts = tuple((round(float(p[0]), 1), round(float(p[1]), 1)) for p in e.get_points())
        return (dt, layer, pts)
    return (dt, layer)


def write_results(numeric, detail):
    (LOG_DIR / "reward.json").write_text(json.dumps(numeric, indent=2))
    (LOG_DIR / "reward_detail.json").write_text(json.dumps({"numeric": numeric, "detail": detail}, indent=2, ensure_ascii=False))
    (LOG_DIR / "reward.txt").write_text(f"{numeric['reward']}\n")
    print(json.dumps(numeric, indent=2))


def main():
    numeric = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_new_sprinkler_heads_grid": 0,
        "gate_pipe_network_topology": 0,
        "gate_hydraulic_pipe_labels": 0,
        "gate_existing_entities_preserved": 0,
        "gate_scope_and_report_json": 0,
    }
    detail = {}

    if not OUT_DXF.exists():
        detail["fatal"] = f"Missing {OUT_DXF}"
        write_results(numeric, detail)
        return

    try:
        orig = ezdxf.readfile(str(ORIG_DXF))
        rev = ezdxf.readfile(str(OUT_DXF))
    except Exception as exc:
        detail["fatal"] = f"DXF parse error: {exc}"
        write_results(numeric, detail)
        return

    orig_msp = list(orig.modelspace())
    rev_msp = list(rev.modelspace())
    orig_by_handle = {str(e.dxf.handle): entity_sig(e) for e in orig_msp}
    rev_by_handle = {str(e.dxf.handle): entity_sig(e) for e in rev_msp}

    # Gate 4: Existing entities preserved
    missing_handles = [h for h in orig_by_handle if h not in rev_by_handle]
    changed_handles = [h for h, sig in orig_by_handle.items() if h in rev_by_handle and rev_by_handle[h] != sig]
    g4_ok = len(missing_handles) == 0 and len(changed_handles) == 0
    numeric["gate_existing_entities_preserved"] = int(g4_ok)
    detail["existing_entities_preserved"] = {
        "ok": bool(g4_ok),
        "orig_count": int(len(orig_by_handle)),
        "rev_count": int(len(rev_by_handle)),
        "missing_handles": int(len(missing_handles)),
        "changed_handles": int(len(changed_handles)),
    }

    added_entities = [e for e in rev_msp if str(e.dxf.handle) not in orig_by_handle]

    # Gate 1: 15 new sprinkler heads on 3x5 grid in converted bay, exact block & layer, zero PF shaft clash
    new_heads = []
    wrong_head_errors = []
    for e in added_entities:
        if e.dxftype() == "INSERT" and str(e.dxf.name) == EXPECTED_BLOCK:
            p = e.dxf.insert
            x, y = float(p.x), float(p.y)
            if str(e.dxf.layer) != EXPECTED_HEAD_LAYER:
                wrong_head_errors.append(f"Head at ({x:.1f},{y:.1f}) on wrong layer {e.dxf.layer}")
            elif BAY_XMIN <= x <= BAY_XMAX and BAY_YMIN <= y <= BAY_YMAX:
                new_heads.append((x, y))
            else:
                wrong_head_errors.append(f"Head outside target bay at ({x:.1f},{y:.1f})")

    # Match 15 heads bijectively to 3x5 grid (tol 150 mm in X and Y so both dY=0 and as-built dY=+50 pass)
    expected_pts = [(x, y) for y in EXPECTED_ROWS_Y for x in EXPECTED_COLS_X]
    matched = set()
    unmatched_expected = []
    for ex, ey in expected_pts:
        best_i = None
        best_d = 1e9
        for i, (hx, hy) in enumerate(new_heads):
            if i in matched:
                continue
            d = math.hypot(hx - ex, hy - ey)
            if abs(hx - ex) <= 150.0 and abs(hy - ey) <= 150.0 and d < best_d:
                best_d = d
                best_i = i
        if best_i is not None:
            matched.add(best_i)
        else:
            unmatched_expected.append([ex, ey])

    shaft_clashes = [
        [round(hx, 1), round(hy, 1)]
        for hx, hy in new_heads
        if hx < PF_SHAFT_XMAX and hy > PF_SHAFT_YMIN
    ]
    g1_ok = (
        len(new_heads) == 15
        and len(matched) == 15
        and len(wrong_head_errors) == 0
        and len(shaft_clashes) == 0
    )
    numeric["gate_new_sprinkler_heads_grid"] = int(g1_ok)
    detail["new_sprinkler_heads_grid"] = {
        "ok": bool(g1_ok),
        "new_heads_count": int(len(new_heads)),
        "matched_grid_count": int(len(matched)),
        "unmatched_expected": unmatched_expected[:5],
        "wrong_head_errors": wrong_head_errors[:5],
        "shaft_clashes": shaft_clashes,
    }

    # Gate 2: Pipe network topology (connected component, ties into header, connects all 15 heads, spans sub-main & 5 rows)
    pipe_segs = []
    for e in added_entities:
        if str(e.dxf.layer) != EXPECTED_PIPE_LAYER:
            continue
        dt = e.dxftype()
        if dt == "LINE":
            s, t = e.dxf.start, e.dxf.end
            pipe_segs.append(((float(s.x), float(s.y)), (float(t.x), float(t.y))))
        elif dt == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in e.get_points()]
            for a, b in zip(pts[:-1], pts[1:]):
                if math.hypot(b[0] - a[0], b[1] - a[1]) > 1.0:
                    pipe_segs.append((a, b))

    pipe_errors = []
    if len(pipe_segs) < 7:
        pipe_errors.append(f"Too few added pipe segments on {EXPECTED_PIPE_LAYER}: {len(pipe_segs)}")
    else:
        # Build connected components with 250 mm adjacency tolerance
        n = len(pipe_segs)
        parent = list(range(n))
        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        def union(i, j):
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj
        for i in range(n):
            for j in range(i + 1, n):
                if seg_seg_dist(pipe_segs[i], pipe_segs[j]) <= 250.0:
                    union(i, j)
        comp_sizes = Counter(find(i) for i in range(n))
        main_comp = comp_sizes.most_common(1)[0][0]
        if len(comp_sizes) > 1:
            pipe_errors.append(f"Added pipe network has {len(comp_sizes)} disconnected components (expected 1)")

        main_segs = [pipe_segs[i] for i in range(n) if find(i) == main_comp]
        # Check tie-in to existing horizontal header at (-92842.8, 64376.1)
        min_tie_d = min(pt_seg_dist(HEADER_TIE_XY[0], HEADER_TIE_XY[1], a[0], a[1], b[0], b[1]) for a, b in main_segs)
        if min_tie_d > 250.0:
            pipe_errors.append(f"Pipe network does not tie into existing header at {HEADER_TIE_XY} (min dist={min_tie_d:.1f} mm)")

        # Check every one of the 15 new heads is within 200 mm of a pipe in the main component
        disconnected_heads = 0
        for hx, hy in new_heads:
            d = min(pt_seg_dist(hx, hy, a[0], a[1], b[0], b[1]) for a, b in main_segs)
            if d > 200.0:
                disconnected_heads += 1
        if len(new_heads) != 15 or disconnected_heads > 0:
            pipe_errors.append(f"{disconnected_heads} of {len(new_heads)} heads not connected to pipe network")

        # Check vertical sub-main exists near SUBMAIN_X spanning >= 12400 mm in Y
        submain_ys = []
        for (x1, y1), (x2, y2) in main_segs:
            if abs(x1 - SUBMAIN_X) <= 250.0 and abs(x2 - SUBMAIN_X) <= 250.0 and abs(y2 - y1) >= 400.0:
                submain_ys.extend([y1, y2])
        if not submain_ys or (max(submain_ys) - min(submain_ys)) < 12400.0:
            span = (max(submain_ys) - min(submain_ys)) if submain_ys else 0.0
            pipe_errors.append(f"Vertical sub-main near X={SUBMAIN_X} spans only {span:.1f} mm (expected >= 12400 mm)")

    g2_ok = len(pipe_errors) == 0
    numeric["gate_pipe_network_topology"] = int(g2_ok)
    detail["pipe_network_topology"] = {
        "ok": bool(g2_ok),
        "added_pipe_segments": int(len(pipe_segs)),
        "errors": pipe_errors,
    }

    # Gate 3: Hydraulic pipe-diameter TEXT annotations in the converted bay on EXPECTED_TEXT_LAYER
    dn_counts = Counter()
    for e in added_entities:
        if e.dxftype() in ("TEXT", "MTEXT") and str(e.dxf.layer) == EXPECTED_TEXT_LAYER:
            p = e.dxf.insert
            x, y = float(p.x), float(p.y)
            if BAY_XMIN - 500 <= x <= BAY_XMAX + 500 and BAY_YMIN - 500 <= y <= BAY_YMAX + 500:
                txt = str(e.dxf.text if e.dxftype() == "TEXT" else e.text).strip().upper()
                if txt in ("DN25", "DN32", "DN40", "DN50", "DN65"):
                    dn_counts[txt] += 1

    label_errors = []
    if dn_counts["DN25"] < 10:
        label_errors.append(f"Expected >=10 DN25 labels in bay, got {dn_counts['DN25']}")
    if dn_counts["DN32"] < 6:
        label_errors.append(f"Expected >=6 DN32 labels in bay, got {dn_counts['DN32']}")
    if dn_counts["DN50"] < 2:
        label_errors.append(f"Expected >=2 DN50 labels in bay, got {dn_counts['DN50']}")
    g3_ok = len(label_errors) == 0
    numeric["gate_hydraulic_pipe_labels"] = int(g3_ok)
    detail["hydraulic_pipe_labels"] = {
        "ok": bool(g3_ok),
        "counts": dict(dn_counts),
        "errors": label_errors,
    }

    # Gate 5: Scope reconciliation & JSON report accuracy
    rep_errors = []
    if not OUT_JSON.exists():
        rep_errors.append(f"Missing {OUT_JSON}")
    else:
        try:
            rep = json.loads(OUT_JSON.read_text())
            if rep.get("in_scope_review_item") != 9:
                rep_errors.append(f"in_scope_review_item={rep.get('in_scope_review_item')} != 9")
            oos = rep.get("out_of_scope_review_items", [])
            if not isinstance(oos, list) or 10 not in oos:
                rep_errors.append(f"out_of_scope_review_items={oos} missing 10")
            if "11" not in str(rep.get("target_sheet", "")):
                rep_errors.append(f"target_sheet={rep.get('target_sheet')} missing '11' (水施-11)")
            if rep.get("sprinkler_block_name") != EXPECTED_BLOCK:
                rep_errors.append(f"sprinkler_block_name={rep.get('sprinkler_block_name')} != {EXPECTED_BLOCK}")
            if rep.get("sprinkler_head_layer") != EXPECTED_HEAD_LAYER:
                rep_errors.append(f"sprinkler_head_layer={rep.get('sprinkler_head_layer')} != {EXPECTED_HEAD_LAYER}")
            if rep.get("sprinkler_pipe_layer") != EXPECTED_PIPE_LAYER:
                rep_errors.append(f"sprinkler_pipe_layer={rep.get('sprinkler_pipe_layer')} != {EXPECTED_PIPE_LAYER}")
            if rep.get("sprinkler_text_layer") != EXPECTED_TEXT_LAYER:
                rep_errors.append(f"sprinkler_text_layer={rep.get('sprinkler_text_layer')} != {EXPECTED_TEXT_LAYER}")
            if rep.get("added_sprinkler_heads_count") != 15:
                rep_errors.append(f"added_sprinkler_heads_count={rep.get('added_sprinkler_heads_count')} != 15")
            sub_x = rep.get("submain_x")
            if not isinstance(sub_x, (int, float)) or abs(float(sub_x) - SUBMAIN_X) > 250.0:
                rep_errors.append(f"submain_x={sub_x} not within 250 mm of {SUBMAIN_X}")
            tie = rep.get("header_tie_in_xy")
            if not (isinstance(tie, list) and len(tie) == 2 and abs(float(tie[0]) - HEADER_TIE_XY[0]) <= 250.0 and abs(float(tie[1]) - HEADER_TIE_XY[1]) <= 250.0):
                rep_errors.append(f"header_tie_in_xy={tie} not within 250 mm of {HEADER_TIE_XY}")
        except Exception as exc:
            rep_errors.append(f"JSON parse error: {exc}")

    g5_ok = len(rep_errors) == 0
    numeric["gate_scope_and_report_json"] = int(g5_ok)
    detail["scope_and_report_json"] = {
        "ok": bool(g5_ok),
        "errors": rep_errors,
    }

    gates = [
        numeric["gate_new_sprinkler_heads_grid"],
        numeric["gate_pipe_network_topology"],
        numeric["gate_hydraulic_pipe_labels"],
        numeric["gate_existing_entities_preserved"],
        numeric["gate_scope_and_report_json"],
    ]
    numeric["partial_score"] = round(sum(gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(g == 1 for g in gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
