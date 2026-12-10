#!/usr/bin/env python3
"""
Static Verifier for Harbor v1.3+ benchmark tasks.
Combines `harbor lint`, real section-aware TOML parsing, Dockerfile leak checks,
non-empty oracle checks, and rubric hygiene checks.

Behavioral verification (Oracle x5, NOP, probes) lives in `factory/gate.py`.

Usage:
  python3 -m factory.verify benchmarks/<benchmark-name>
  python3 -m factory.verify templates/harbor_hybrid_rubric
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def parse_toml(text: str) -> dict[str, Any]:
    """Parse TOML using stdlib tomllib (3.11+) with a section-aware fallback for 3.9/3.10."""
    try:
        import tomllib  # type: ignore[import-not-found]
        return tomllib.loads(text)
    except ImportError:
        pass

    root: dict[str, Any] = {}
    cur = root
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # Strip inline comments outside quotes (simple heuristic)
        in_str = None
        cleaned = []
        for ch in line:
            if ch in ('"', "'") and (not cleaned or cleaned[-1] != "\\"):
                if in_str is None:
                    in_str = ch
                elif in_str == ch:
                    in_str = None
            if ch == "#" and in_str is None:
                break
            cleaned.append(ch)
        line = "".join(cleaned).strip()
        if not line:
            continue
        if line.startswith("[[") and line.endswith("]]"):
            keys = [k.strip() for k in line[2:-2].split(".")]
            target = root
            for k in keys[:-1]:
                target = target.setdefault(k, {})
            arr = target.setdefault(keys[-1], [])
            item: dict[str, Any] = {}
            arr.append(item)
            cur = item
        elif line.startswith("[") and line.endswith("]"):
            keys = [k.strip() for k in line[1:-1].split(".")]
            cur = root
            for k in keys:
                cur = cur.setdefault(k, {})
        elif "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if v == "true":
                val: Any = True
            elif v == "false":
                val = False
            else:
                try:
                    val = ast.literal_eval(v)
                except Exception:
                    val = v.strip('"').strip("'")
            cur[k] = val
    return root


def resolve_harbor_bin() -> str | None:
    found = shutil.which("harbor")
    if found:
        return found
    local_bin = Path.home() / ".local/bin/harbor"
    if local_bin.is_file():
        return str(local_bin)
    return None


_FORBIDDEN_COPY_SEGMENTS = {
    "solution",
    "tests",
    "answer_key",
    "ground_truth",
    "key.json",
    "reference.step",
    "reference",
}


def check_dockerfile_leaks(dockerfile: Path) -> list[str]:
    """Token-based check for COPY/ADD leaking solution/, tests/, or answer keys."""
    errors: list[str] = []
    for lineno, raw in enumerate(dockerfile.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(COPY|ADD)\s+(.+)$", line, re.IGNORECASE)
        if not m:
            continue
        try:
            tokens = shlex.split(m.group(2))
        except ValueError:
            tokens = m.group(2).split()
        # Strip flags like --from=... --chown=...
        args = [t for t in tokens if not t.startswith("--")]
        if len(args) < 2:
            continue
        sources = args[:-1]
        for src in sources:
            parts = {p.lower() for p in Path(src).parts if p not in (".", "..", "/")}
            hit = parts & _FORBIDDEN_COPY_SEGMENTS
            if hit:
                errors.append(
                    f"environment/Dockerfile:{lineno} copies forbidden path segment(s) {sorted(hit)} from '{src}'"
                )
    return errors


def _has_active_shell_code(script: Path) -> bool:
    for raw in script.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line in ("set -e", "set -eu", "set -euo pipefail", "exit 0"):
            continue
        return True
    return False


def run_harbor_lint(task_dir: Path) -> tuple[list[str], list[str]]:
    harbor_bin = resolve_harbor_bin()
    if harbor_bin is None:
        return [], ["harbor CLI not found; skipped `harbor lint`"]
    try:
        proc = subprocess.run(
            [harbor_bin, "lint", str(task_dir)],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as e:
        return [], [f"harbor lint could not run ({e}); skipped"]

    if proc.returncode == 0:
        return [], []
    out = (proc.stdout + "\n" + proc.stderr).strip()
    # Filter only meaningful lines
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return [f"harbor lint failed: {' | '.join(lines[:4])}"], []


_STATIC_SOLUTION_EXTS = {
    ".json", ".step", ".stp", ".dxf", ".dwg", ".xlsx", ".xls", ".csv", ".pdf", ".docx",
}


def check_evidence_map(task_dir: Path) -> tuple[list[str], list[str], set[str]]:
    """Validate tests/evidence_map.json (Rule 2: every scored value has an environment/ source)."""
    errors: list[str] = []
    warnings: list[str] = []
    keys: set[str] = set()
    em_path = task_dir / "tests/evidence_map.json"
    if not em_path.is_file():
        if "_canary" not in task_dir.parts:
            warnings.append("Missing tests/evidence_map.json (recommended by TASK_DESIGN_BRIEF Rule 2)")
        return errors, warnings, keys

    try:
        em = json.loads(em_path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"tests/evidence_map.json invalid JSON: {e}"], warnings, keys

    scored = em.get("scored_values")
    if not isinstance(scored, dict) or not scored:
        errors.append("tests/evidence_map.json must contain a non-empty 'scored_values' object")
        return errors, warnings, keys

    for key_name, meta in scored.items():
        keys.add(str(key_name))
        if not isinstance(meta, dict):
            errors.append(f"evidence_map '{key_name}' must be an object with source_files, location, derivation")
            continue
        srcs = meta.get("source_files")
        if not isinstance(srcs, list) or not srcs:
            errors.append(f"evidence_map '{key_name}' missing non-empty 'source_files' list")
        else:
            for rel in srcs:
                rel_s = str(rel).lstrip("./")
                if not rel_s.startswith("environment/"):
                    errors.append(f"evidence_map '{key_name}' points outside environment/: {rel!r}")
                elif not (task_dir / rel_s).exists():
                    errors.append(f"evidence_map '{key_name}' references missing file: {rel!r}")
        if not str(meta.get("location") or "").strip():
            errors.append(f"evidence_map '{key_name}' missing 'location'")
        if not str(meta.get("derivation") or "").strip():
            errors.append(f"evidence_map '{key_name}' missing 'derivation'")

    return errors, warnings, keys


def check_solution_prebaked(task_dir: Path) -> list[str]:
    """Warn if solution/ ships a stored answer file instead of computing from environment/."""
    sol_dir = task_dir / "solution"
    if not sol_dir.is_dir():
        return []
    prebaked = [
        str(p.relative_to(task_dir))
        for p in sorted(sol_dir.rglob("*"))
        if p.is_file() and p.suffix.lower() in _STATIC_SOLUTION_EXTS
    ]
    if prebaked:
        return [
            f"solution/ contains stored data file(s) {prebaked[:4]}; ensure solve.sh computes from environment/ rather than copying a pre-baked answer"
        ]
    return []


def verify_task(task_dir: Path, run_lint: bool = True, strict_evidence: bool = False) -> tuple[list[str], list[str], str, set[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    world_id = ""

    toml_path = task_dir / "task.toml"
    instr_path = task_dir / "instruction.md"
    dockerfile = task_dir / "environment/Dockerfile"
    test_sh = task_dir / "tests/test.sh"
    grade_py = task_dir / "tests/grade.py"
    solve_sh = task_dir / "solution/solve.sh"
    rubric_json = task_dir / "tests/rubric.json"
    judge_toml = task_dir / "tests/judge.toml"

    # 1. Required files
    for req in [toml_path, instr_path, dockerfile, test_sh, grade_py]:
        if not req.exists():
            errors.append(f"Missing required file: {req.relative_to(task_dir)}")
    if not solve_sh.exists():
        errors.append("Missing solution/solve.sh (required for Oracle CI gate)")
    elif not _has_active_shell_code(solve_sh):
        errors.append("solution/solve.sh has no active commands (empty oracle)")

    # 2. Parsed task.toml isolation & schema checks
    if toml_path.exists():
        try:
            cfg = parse_toml(toml_path.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"task.toml parse error: {e}")
            cfg = {}

        if cfg.get("schema_version") != "1.3":
            errors.append(f'task.toml schema_version must be "1.3" (got {cfg.get("schema_version")!r})')

        meta_cfg = cfg.get("metadata") if isinstance(cfg.get("metadata"), dict) else {}
        world_id = str(meta_cfg.get("world_id") or "")

        agent_cfg = cfg.get("agent") if isinstance(cfg.get("agent"), dict) else {}
        if agent_cfg.get("network_mode") != "no-network":
            errors.append(
                f'task.toml [agent].network_mode must be "no-network" (got {agent_cfg.get("network_mode")!r})'
            )

        ver_cfg = cfg.get("verifier") if isinstance(cfg.get("verifier"), dict) else {}
        if ver_cfg.get("environment_mode") != "separate":
            errors.append(
                f'task.toml [verifier].environment_mode must be "separate" (got {ver_cfg.get("environment_mode")!r})'
            )

        artifacts = cfg.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            warnings.append("task.toml should declare a non-empty artifacts = [...] list")

    # 3. Token-based Dockerfile leak check
    if dockerfile.exists():
        errors.extend(check_dockerfile_leaks(dockerfile))

    # 4. Tamper guard check ONLY when an untrusted agentic judge runs in verifier
    is_judged = judge_toml.exists() or rubric_json.exists()
    if is_judged and test_sh.exists():
        active_test_lines = "\n".join(
            ln for ln in test_sh.read_text(encoding="utf-8").splitlines()
            if not ln.lstrip().startswith("#")
        )
        has_guard = any(tok in active_test_lines for tok in ("sha256sum", "shasum", "guard.py"))
        if not has_guard:
            errors.append("Judge-scored task tests/test.sh missing active anti-tamper guard (sha256sum/shasum/guard.py)")

    # 5. Rubric hygiene checks (if rubric.json present)
    if rubric_json.exists():
        try:
            rub = json.loads(rubric_json.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"tests/rubric.json invalid JSON: {e}")
            rub = None

        if isinstance(rub, dict):
            if rub.get("gating_rule") != "hard_critical_gate":
                errors.append("rubric.json must enforce gating_rule = 'hard_critical_gate'")
            if not rub.get("anti_scattergunning"):
                errors.append("rubric.json must enable anti_scattergunning = true")
            criteria = rub.get("criteria") or []
            if not any(c.get("severity") == "critical_gate" for c in criteria):
                errors.append("rubric.json has zero critical_gate criteria")
            for c in criteria:
                cid = c.get("id", "?")
                if c.get("binary") is not True:
                    errors.append(f"Criterion {cid} must be binary: true")
                desc = c.get("description", "")
                if len(desc) > 260:
                    warnings.append(f"Criterion {cid} is very long ({len(desc)} chars); check if compound")

    # 6. Evidence map & pre-baked solution checks (TASK_DESIGN_BRIEF Rules 2 & 9)
    em_err, em_warn, em_keys = check_evidence_map(task_dir)
    errors.extend(em_err)
    if strict_evidence and not (task_dir / "tests/evidence_map.json").is_file() and "_canary" not in task_dir.parts:
        errors.append("Missing required tests/evidence_map.json (--strict-evidence-map)")
    else:
        warnings.extend(em_warn)
    warnings.extend(check_solution_prebaked(task_dir))

    # 7. Harbor official lint
    if run_lint:
        l_err, l_warn = run_harbor_lint(task_dir)
        errors.extend(l_err)
        warnings.extend(l_warn)

    return errors, warnings, world_id, em_keys


def find_tasks(target: Path) -> list[Path]:
    if (target / "task.toml").exists():
        return [target]
    return sorted(p.parent for p in target.rglob("task.toml"))


def main():
    ap = argparse.ArgumentParser(description="Static verifier for Harbor v1.3+ tasks")
    ap.add_argument("target", type=Path, help="Task directory or benchmark folder")
    ap.add_argument("--no-harbor-lint", action="store_true", help="Skip invoking `harbor lint`")
    ap.add_argument("--strict-evidence-map", action="store_true", help="Fail if tests/evidence_map.json is missing")
    args = ap.parse_args()

    tasks = find_tasks(args.target)
    if not tasks:
        print(f"No task.toml found under {args.target}", file=sys.stderr)
        sys.exit(2)

    total_err = 0
    world_keys: dict[str, list[tuple[str, set[str]]]] = {}
    for t in tasks:
        errs, warns, wid, em_keys = verify_task(t, run_lint=not args.no_harbor_lint, strict_evidence=args.strict_evidence_map)
        if wid and em_keys:
            world_keys.setdefault(wid, []).append((t.name, em_keys))
        status = "PASS" if not errs else "FAIL"
        print(f"[{status}] {t}")
        for w in warns:
            print(f"  [WARN] {w}")
        for e in errs:
            print(f"  [ERR]  {e}")
        total_err += len(errs)

    # Rule 9: flag subset keys within the same world
    for wid, entries in world_keys.items():
        for i, (name_a, keys_a) in enumerate(entries):
            for j, (name_b, keys_b) in enumerate(entries):
                if i != j and keys_a and keys_a.issubset(keys_b):
                    print(f"  [WARN] World '{wid}': task '{name_a}' scored keys are a subset of '{name_b}' (not independent)")

    print(f"\nChecked {len(tasks)} task(s): {'ALL PASSED' if total_err == 0 else f'{total_err} error(s)'}")
    sys.exit(0 if total_err == 0 else 1)


if __name__ == "__main__":
    main()
