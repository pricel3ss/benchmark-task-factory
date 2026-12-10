#!/usr/bin/env python3
"""Deterministic verifier for knox-acq-02-cutoff-prorations-trueup-audit.

Enforces:
1. Strict JSON schema & finite numeric parsing (rejects NaN/Inf/booleans/strings).
2. Coherent whole-set variant evaluation via tests/variants.json (never mix-and-match).
3. 100% Critical Gate on core audited category totals and final incremental cash true-up.
4. 1-to-1 distinct companion-gated discrepancy flag matching (used_indices prevents a single
   keyword-stuffed flag from matching multiple categories) + anti-spam cap (max_flags = 10).
5. Numeric-only /logs/verifier/reward.json (int/float values only) + full diagnostics in
   /logs/verifier/reward_detail.json.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

# (dot_path, expected_value, abs_tol, weight, is_critical)
NUMERIC_SPECS: list[tuple[str, float, float, float, bool]] = [
    # 1. Preliminary Schedule Summary (weight sum = 0.04)
    ("preliminary_schedule_summary.preliminary_due_purchaser_total", 123018.72, 0.02, 0.02, False),
    ("preliminary_schedule_summary.preliminary_due_seller_total", 122747.66, 0.02, 0.02, False),
    # 2. Personal Property Tax Audit (weight sum = 0.12)
    ("personal_property_tax_audit.schedule_entered_amount", 4878.66, 0.02, 0.02, False),
    ("personal_property_tax_audit.supporting_tab_sum_amount", 4787.66, 0.02, 0.02, False),
    (
        "personal_property_tax_audit.already_credited_on_closing_statement_amount",
        4740.43,
        0.02,
        0.03,
        True,
    ),
    (
        "personal_property_tax_audit.audited_remaining_pp_tax_due_purchaser",
        47.23,
        0.02,
        0.025,
        False,
    ),
    (
        "personal_property_tax_audit.net_adjustment_to_purchaser_credit",
        -4831.43,
        0.02,
        0.025,
        False,
    ),
    # 3. Utilities Accrual Audit (weight sum = 0.20)
    ("utilities_accrual_audit.electric_billing_cycle_days", 30.0, 0.0, 0.015, False),
    ("utilities_accrual_audit.electric_seller_accrual_days", 28.0, 0.0, 0.015, False),
    ("utilities_accrual_audit.audited_electric_credit_to_purchaser", 10295.29, 0.02, 0.02, False),
    ("utilities_accrual_audit.water_sewer_billing_cycle_days", 32.0, 0.0, 0.02, False),
    ("utilities_accrual_audit.water_sewer_seller_accrual_days", 23.0, 0.0, 0.015, False),
    (
        "utilities_accrual_audit.audited_water_sewer_credit_to_purchaser",
        5470.44,
        0.02,
        0.02,
        False,
    ),
    ("utilities_accrual_audit.gas_billing_cycle_days", 32.0, 0.0, 0.015, False),
    ("utilities_accrual_audit.gas_seller_accrual_days", 23.0, 0.0, 0.015, False),
    ("utilities_accrual_audit.audited_gas_credit_to_purchaser", 1725.92, 0.02, 0.02, False),
    (
        "utilities_accrual_audit.audited_total_utilities_credit_to_purchaser",
        17491.65,
        0.03,
        0.025,
        True,
    ),
    ("utilities_accrual_audit.net_adjustment_to_purchaser_credit", -2849.91, 0.03, 0.02, False),
    # 4. Accrued Expenses Audit (weight sum = 0.10)
    (
        "accrued_expenses_audit.preliminary_accrued_expenses_due_purchaser",
        739.10,
        0.02,
        0.015,
        False,
    ),
    ("accrued_expenses_audit.misprorated_row_count", 1.0, 0.0, 0.01, False),
    ("accrued_expenses_audit.misprorated_rows_preliminary_sum", 671.30, 0.02, 0.015, False),
    ("accrued_expenses_audit.misprorated_rows_audited_sum", 194.89, 0.02, 0.02, False),
    (
        "accrued_expenses_audit.audited_total_accrued_expenses_due_purchaser",
        262.69,
        0.02,
        0.02,
        True,
    ),
    ("accrued_expenses_audit.net_adjustment_to_purchaser_credit", -476.41, 0.02, 0.02, False),
    # 5. Prepaids Audit (weight sum = 0.12)
    ("prepaids_audit.preliminary_prepaids_credit_to_seller", 14603.76, 0.02, 0.015, False),
    ("prepaids_audit.disallowed_prepaid_row_count", 2.0, 0.0, 0.01, False),
    ("prepaids_audit.disallowed_prepaid_smallest_schedule_amount", 55.00, 0.02, 0.015, False),
    (
        "prepaids_audit.disallowed_prepaid_largest_schedule_amount",
        98.04,
        0.02,
        0.02,
        False,
    ),
    ("prepaids_audit.largest_disallowed_invoice_actual_post_closing_days", 175.0, 0.0, 0.02, False),
    ("prepaids_audit.audited_total_prepaids_credit_to_seller", 14450.72, 0.02, 0.02, True),
    ("prepaids_audit.net_adjustment_to_seller_credit", -153.04, 0.02, 0.02, False),
    # 6. Inventories Audit (weight sum = 0.18)
    ("inventories_audit.preliminary_inventories_credit_to_seller", 68156.07, 0.02, 0.01, False),
    ("inventories_audit.audited_linen_credit_to_seller", 0.00, 0.01, 0.025, True),
    ("inventories_audit.linen_schedule_extension_discrepancy", 5.01, 0.02, 0.02, False),
    ("inventories_audit.audited_gift_shop_credit_to_seller", 419.73, 0.02, 0.01, False),
    ("inventories_audit.audited_food_credit_to_seller", 5611.59, 0.02, 0.02, False),
    ("inventories_audit.food_schedule_extension_discrepancy", 16.89, 0.02, 0.02, False),
    (
        "inventories_audit.beverage_storeroom_formula_omission_amount",
        21.60,
        0.02,
        0.02,
        False,
    ),
    (
        "inventories_audit.audited_beverage_storeroom_credit_to_seller",
        6695.52,
        0.03,
        0.02,
        False,
    ),
    ("inventories_audit.audited_total_inventories_credit_to_seller", 12726.84, 0.03, 0.02, True),
    ("inventories_audit.net_adjustment_to_seller_credit", -55429.23, 0.03, 0.015, False),
    # 7. Final True-Up Settlement (weight sum = 0.14)
    ("final_trueup_settlement.audited_due_purchaser_total", 114860.97, 0.05, 0.03, False),
    ("final_trueup_settlement.audited_due_seller_total", 67165.39, 0.05, 0.03, False),
    (
        "final_trueup_settlement.audited_net_proration_credit_due_purchaser",
        47695.58,
        0.05,
        0.04,
        True,
    ),
    (
        "final_trueup_settlement.incremental_trueup_cash_due_from_seller_to_purchaser",
        47424.52,
        0.05,
        0.04,
        True,
    ),
]

# 8. 1-to-1 Distinct Companion-Gated Flags (weight sum = 0.10; 5 flags x 0.02; max_flags = 10)
MAX_FLAGS_ALLOWED = 10
FLAG_SPECS: list[dict[str, Any]] = [
    {
        "id": "pp_tax_double_credit_and_transposition",
        "weight": 0.02,
        "keywords_any": ["personal property", "pp tax", "transpos", "closing statement"],
        "expected_amounts": [4831.43, 4740.43, 4878.66, 91.00],
        "tol": 0.05,
    },
    {
        "id": "kub_utility_cycles_and_cutoff",
        "weight": 0.02,
        "keywords_any": ["kub", "utilit", "32", "water", "electric", "gas"],
        "expected_amounts": [2849.91, 2849.92, 2850.07, 17491.65, 17491.50],
        "tol": 0.05,
    },
    {
        "id": "accrued_elevator_formula_overwrite",
        "weight": 0.02,
        "keywords_any": ["elevator", "b11", "i11", "accrued"],
        "expected_amounts": [476.41, 671.30, 194.89],
        "tol": 0.05,
    },
    {
        "id": "prepaids_expired_and_chamber",
        "weight": 0.02,
        "keywords_any": ["in10sity", "18846", "chamber", "prepaid", "expired"],
        "expected_amounts": [153.04, 55.00, 98.04],
        "tol": 0.05,
    },
    {
        "id": "linen_and_fb_inventory_audit",
        "weight": 0.02,
        "keywords_any": ["linen", "operating equipment", "par", "amberbock", "mustard", "inventor"],
        "expected_amounts": [55429.23, 55829.23, 54220.02, 1192.32, 1592.32, 21.60, 16.89, 5.01],
        "tol": 0.05,
    },
]


def _get_dot(data: dict[str, Any], dot_path: str) -> Any:
    cur: Any = data
    for part in dot_path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _as_finite_float(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) else None
    return None


def _evaluate_variant(
    payload: dict[str, Any], variant: dict[str, Any]
) -> dict[str, Any]:
    overrides: dict[str, float] = variant.get("overrides", {})

    item_results: dict[str, dict[str, Any]] = {}
    numeric_earned = 0.0
    numeric_total = 0.0
    critical_total = 0
    critical_passed = 0

    for dot_path, base_exp, tol, weight, is_crit in NUMERIC_SPECS:
        numeric_total += weight
        if is_crit:
            critical_total += 1
        exp_val = float(overrides.get(dot_path, base_exp))
        actual_num = _as_finite_float(_get_dot(payload, dot_path))
        passed = actual_num is not None and abs(actual_num - exp_val) <= tol

        if passed:
            numeric_earned += weight
            if is_crit:
                critical_passed += 1

        item_results[dot_path] = {
            "expected": exp_val,
            "actual": actual_num,
            "tol": tol,
            "weight": weight,
            "critical": is_crit,
            "passed": passed,
        }

    # 1-to-1 distinct flag matching + anti-spam cap
    raw_flags = payload.get("audit_discrepancy_flags")
    flag_spam_tripped = False
    flag_earned = 0.0
    flag_total = sum(float(f["weight"]) for f in FLAG_SPECS)
    flag_results: dict[str, Any] = {}

    if isinstance(raw_flags, list):
        if len(raw_flags) > MAX_FLAGS_ALLOWED:
            flag_spam_tripped = True
            for spec in FLAG_SPECS:
                flag_results[spec["id"]] = {
                    "passed": False,
                    "reason": f"flag_count_exceeded ({len(raw_flags)} > {MAX_FLAGS_ALLOWED})",
                }
        else:
            used_indices: set[int] = set()
            for spec in FLAG_SPECS:
                matched = False
                for idx, entry in enumerate(raw_flags):
                    if idx in used_indices or not isinstance(entry, dict):
                        continue
                    amt = _as_finite_float(entry.get("dollar_impact"))
                    if amt is None:
                        continue
                    amt_ok = any(
                        abs(abs(amt) - float(exp_a)) <= float(spec["tol"])
                        for exp_a in spec["expected_amounts"]
                    )
                    if not amt_ok:
                        continue
                    blob = " ".join(
                        str(entry.get(k, "") or "")
                        for k in ("flag_id", "category", "source_file", "explanation")
                    ).lower()
                    if any(kw in blob for kw in spec["keywords_any"]):
                        matched = True
                        used_indices.add(idx)
                        break
                if matched:
                    flag_earned += float(spec["weight"])
                flag_results[spec["id"]] = {"passed": matched, "weight": spec["weight"]}
    else:
        for spec in FLAG_SPECS:
            flag_results[spec["id"]] = {"passed": False, "reason": "flags_not_list"}

    total_weight = numeric_total + flag_total
    raw_score = (numeric_earned + flag_earned) / total_weight if total_weight > 0 else 0.0
    critical_ok = critical_passed == critical_total
    final_reward = round(raw_score, 6) if critical_ok else 0.0
    if abs(final_reward - 1.0) < 1e-6:
        final_reward = 1.0

    return {
        "variant_id": variant["variant_id"],
        "final_reward": final_reward,
        "raw_partial_score": round(raw_score, 6),
        "critical_gate_passed": critical_ok,
        "critical_passed": critical_passed,
        "critical_total": critical_total,
        "numeric_earned": round(numeric_earned, 6),
        "numeric_total": round(numeric_total, 6),
        "flag_earned": round(flag_earned, 6),
        "flag_total": round(flag_total, 6),
        "flag_spam_tripped": flag_spam_tripped,
        "items": item_results,
        "flags": flag_results,
    }


def _write_outputs(
    log_dir: Path, reward_payload: dict[str, float | int], detail_payload: dict[str, Any]
) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    clean_reward: dict[str, float | int] = {}
    for k, v in reward_payload.items():
        if isinstance(v, bool):
            clean_reward[k] = int(v)
        elif isinstance(v, int):
            clean_reward[k] = int(v)
        else:
            clean_reward[k] = float(v)

    (log_dir / "reward.json").write_text(
        json.dumps(clean_reward, indent=2) + "\n", encoding="utf-8"
    )
    (log_dir / "reward.txt").write_text(f"{clean_reward['reward']}\n", encoding="utf-8")
    (log_dir / "reward_detail.json").write_text(
        json.dumps(detail_payload, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    tests_dir = Path(os.environ.get("TESTS_DIR", str(Path(__file__).resolve().parent)))
    log_dir = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))

    artifact = workspace / "output/proration_trueup_audit.json"
    if not artifact.is_file():
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "missing_deliverable": 1,
            },
            {"error": f"Deliverable not found at {artifact}"},
        )
        return 0

    max_file_size = 200 * 1024
    if artifact.stat().st_size > max_file_size:
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "oversized_deliverable": 1,
            },
            {
                "error": (
                    f"Deliverable exceeds {max_file_size} bytes "
                    f"({artifact.stat().st_size} bytes)"
                )
            },
        )
        return 0

    try:
        payload = json.loads(artifact.read_text(encoding="utf-8"))
    except Exception as exc:
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "invalid_json": 1,
            },
            {"error": f"Invalid JSON: {exc}"},
        )
        return 0

    if not isinstance(payload, dict):
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "invalid_json": 1,
            },
            {"error": "Top-level JSON value must be an object"},
        )
        return 0

    variants_doc = json.loads((tests_dir / "variants.json").read_text(encoding="utf-8"))
    evals = [_evaluate_variant(payload, v) for v in variants_doc.get("variants", [])]
    best = max(evals, key=lambda r: (r["final_reward"], r["raw_partial_score"]))

    _write_outputs(
        log_dir,
        {
            "reward": float(best["final_reward"]),
            "partial_score": float(best["raw_partial_score"]),
            "critical_gate_passed": 1 if best["critical_gate_passed"] else 0,
            "critical_passed": int(best["critical_passed"]),
            "critical_total": int(best["critical_total"]),
            "numeric_score": float(best["numeric_earned"]),
            "flag_score": float(best["flag_earned"]),
            "flag_spam_tripped": 1 if best["flag_spam_tripped"] else 0,
        },
        {
            "selected_variant": best["variant_id"],
            "best_result": best,
            "all_variant_summaries": [
                {
                    "variant_id": e["variant_id"],
                    "final_reward": e["final_reward"],
                    "raw_partial_score": e["raw_partial_score"],
                    "critical_gate_passed": e["critical_gate_passed"],
                }
                for e in evals
            ],
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
