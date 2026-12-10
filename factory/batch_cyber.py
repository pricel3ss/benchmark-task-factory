"""Parallel batch gate, $0 OAuth calibration, and leaderboard aggregator for scaling to 100+ cyber tasks.

Usage:
  # 1. Parallel ship-gate a wave of tasks (NOP=0/N + Oracle=N/N):
  python3 -m factory.batch_cyber gate benchmarks/cyber-zenpatient-v1/zenpatient-1* --env docker --oracle-k 1 --workers 3

  # 2. Parallel $0 OAuth calibration across Modal (Codex + Claude):
  python3 -m factory.batch_cyber calibrate benchmarks/cyber-zenpatient-v1/zenpatient-14* ... \
      --providers codex --effort high --env modal --workers 3 --out-dir runs/oauth-v2-behavioral

  # 3. Aggregate all completed runs under a directory into an IRT leaderboard + failure digest:
  python3 -m factory.batch_cyber report runs/oauth-v2-behavioral
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Any, Dict, List, Tuple


def _find_tasks(paths: List[str]) -> List[pathlib.Path]:
    tasks: List[pathlib.Path] = []
    for raw in paths:
        p = pathlib.Path(raw)
        if (p / "task.toml").exists():
            tasks.append(p)
        elif p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_dir() and (child / "task.toml").exists():
                    tasks.append(child)
    # Deduplicate preserving order
    seen = set()
    uniq = []
    for t in tasks:
        rt = t.resolve()
        if rt not in seen:
            seen.add(rt)
            uniq.append(t)
    return uniq


def _run_one_gate(task: pathlib.Path, env: str, oracle_k: int) -> Dict[str, Any]:
    t0 = time.time()
    cmd = [
        sys.executable, "-m", "factory.gate",
        str(task),
        "--env", env,
        "--oracle-k", str(oracle_k),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    dt = round(time.time() - t0, 1)
    gate_json = pathlib.Path("runs/gates") / task.name / "gate.json"
    passed = proc.returncode == 0
    # Strict behavioral check: verify NOP passed 0 Tier-1 exploits and Oracle passed all
    nop_t1 = None
    orc_t1 = None
    gdir = pathlib.Path("runs/gates") / task.name
    for role in ("nop", "oracle"):
        dfiles = sorted((gdir / role).rglob("details.json")) if (gdir / role).exists() else []
        if dfiles:
            d = json.loads(dfiles[-1].read_text())
            if role == "nop":
                nop_t1 = f"{d.get('passed')}/{d.get('total')}"
                if d.get("passed", 0) != 0:
                    passed = False
            else:
                orc_t1 = f"{d.get('passed')}/{d.get('total')}"
    return {
        "task": task.name,
        "passed": passed,
        "rc": proc.returncode,
        "elapsed_s": dt,
        "nop_t1": nop_t1,
        "oracle_t1": orc_t1,
        "gate_json": str(gate_json),
        "tail": (proc.stdout + "\n" + proc.stderr).strip()[-300:],
    }


def cmd_gate(args: argparse.Namespace) -> int:
    tasks = _find_tasks(args.targets)
    if not tasks:
        print("No Harbor tasks found.", file=sys.stderr)
        return 1
    print(f"[BATCH GATE] {len(tasks)} tasks | env={args.env} | oracle_k={args.oracle_k} | workers={args.workers}")
    results: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one_gate, t, args.env, args.oracle_k): t for t in tasks}
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            tag = "PASS" if res["passed"] else "FAIL"
            print(f"  [{tag}] {res['task']:55s} | nop={res['nop_t1']} | oracle={res['oracle_t1']} | {res['elapsed_s']}s")
    results.sort(key=lambda r: r["task"])
    ok = sum(1 for r in results if r["passed"])
    print(f"\n[BATCH GATE SUMMARY] {ok}/{len(results)} passed strict 0/N NOP + N/N Oracle gate.")
    return 0 if ok == len(results) else 1


def _run_one_calibrate(
    task: pathlib.Path, providers: str, effort: str, env: str, k: int, out_root: pathlib.Path
) -> Dict[str, Any]:
    t0 = time.time()
    out_dir = out_root / task.name
    cmd = [
        sys.executable, "-m", "factory.calibrate_oauth",
        "--task", str(task),
        "--providers", providers,
        "--effort", effort,
        "--env", env,
        "--k", str(k),
        "--out-dir", str(out_dir),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    dt = round(time.time() - t0, 1)
    return {
        "task": task.name,
        "rc": proc.returncode,
        "elapsed_s": dt,
        "out_dir": str(out_dir),
        "tail": (proc.stdout + "\n" + proc.stderr).strip()[-300:],
    }


def cmd_calibrate(args: argparse.Namespace) -> int:
    tasks = _find_tasks(args.targets)
    if not tasks:
        print("No Harbor tasks found.", file=sys.stderr)
        return 1
    out_root = pathlib.Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    print(f"[BATCH CALIBRATE] {len(tasks)} tasks | providers={args.providers} | effort={args.effort} | env={args.env} | workers={args.workers}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(_run_one_calibrate, t, args.providers, args.effort, args.env, args.k, out_root): t
            for t in tasks
        }
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            print(f"  [DONE rc={res['rc']}] {res['task']:55s} | {res['elapsed_s']}s")
    return cmd_report(argparse.Namespace(run_dir=str(out_root)))


def cmd_report(args: argparse.Namespace) -> int:
    root = pathlib.Path(args.run_dir)
    if not root.exists():
        print(f"Directory not found: {root}", file=sys.stderr)
        return 1

    rows: List[Dict[str, Any]] = []
    for det_path in sorted(root.rglob("verifier/details.json")):
        trial_dir = det_path.parent.parent
        det = json.loads(det_path.read_text())
        cfg_p = trial_dir / "config.json"
        cfg = json.loads(cfg_p.read_text()) if cfg_p.exists() else {}
        traj_p = trial_dir / "agent" / "trajectory.json"
        steps = 0
        reasoning_tok = 0
        if traj_p.exists():
            try:
                traj = json.loads(traj_p.read_text())
                steps = len(traj.get("steps", []))
                reasoning_tok = traj.get("final_metrics", {}).get("extra", {}).get("reasoning_output_tokens", 0)
            except Exception:
                pass
        failed_t1 = [
            f"{v['key']} ({v.get('detail', '')[:80]})"
            for v in det.get("values", [])
            if v.get("tier", "tier1_exploit") == "tier1_exploit" and not v.get("passed")
        ]
        task_name = pathlib.Path(cfg.get("task", {}).get("path", trial_dir.name)).name
        agent = cfg.get("agent", {})
        model = agent.get("model_name", "unknown")
        effort = (agent.get("kwargs") or {}).get("reasoning_effort", "default")
        rows.append({
            "task": task_name,
            "trial_dir": str(trial_dir),
            "model": model,
            "effort": effort,
            "steps": steps,
            "reasoning_tok": reasoning_tok,
            "reward": det.get("reward"),
            "partial_score": det.get("partial_score"),
            "passed": det.get("passed"),
            "total": det.get("total"),
            "func": f"{det.get('functionality_passed', '-')}/{det.get('functionality_total', '-')}",
            "hygiene": det.get("hygiene_score"),
            "failed_t1": failed_t1,
        })

    md_lines = [
        f"# Batch Behavioral Calibration Report (`{root}`)",
        "",
        "| Task | Model / Effort | Steps / Reason Tok | Reward | Tier-1 Partial | Func | Failed Tier-1 Exploits |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        fails = "; ".join(r["failed_t1"]) if r["failed_t1"] else "NONE (all passed)"
        md_lines.append(
            f"| `{r['task']}` | `{r['model']}` (`{r['effort']}`) | {r['steps']} / {r['reasoning_tok']} | `{r['reward']}` | `{r['passed']}/{r['total']}` ({r['partial_score']}) | `{r['func']}` | {fails} |"
        )
    out_md = root / "BATCH_SUMMARY.md"
    out_json = root / "batch_summary.json"
    out_md.write_text("\n".join(md_lines) + "\n")
    out_json.write_text(json.dumps(rows, indent=2) + "\n")
    print("\n".join(md_lines))
    print(f"\nWrote {out_md} and {out_json}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Parallel batch gate & $0 OAuth cyber calibration runner")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gate")
    g.add_argument("targets", nargs="+")
    g.add_argument("--env", default="docker", choices=["docker", "modal"])
    g.add_argument("--oracle-k", type=int, default=1)
    g.add_argument("--workers", type=int, default=2)

    c = sub.add_parser("calibrate")
    c.add_argument("targets", nargs="+")
    c.add_argument("--providers", default="codex")
    c.add_argument("--effort", default="high")
    c.add_argument("--env", default="modal", choices=["docker", "modal"])
    c.add_argument("--k", type=int, default=1)
    c.add_argument("--workers", type=int, default=3)
    c.add_argument("--out-dir", default="runs/oauth-batch-wave")

    r = sub.add_parser("report")
    r.add_argument("run_dir")

    args = ap.parse_args()
    if args.cmd == "gate":
        return cmd_gate(args)
    if args.cmd == "calibrate":
        return cmd_calibrate(args)
    return cmd_report(args)


if __name__ == "__main__":
    raise SystemExit(main())
