#!/usr/bin/env python3
"""
Behavioral Ship Gate for Harbor v1.3+ benchmark tasks (P0 #3).

Enforces the two-sided automated gate via real Harbor execution:
  1. Oracle (`solution/solve.sh`): passes k=5/5 trials, all `reward_valid == true`
  2. No-op (`nop` agent): fails k=1/1 trial, `reward_valid == true` and reward < threshold

Writes a checksum-locked `gate.json` under `--out-dir/<task_id>/gate.json`
which `factory.calibrate` checks before allowing paid model rollouts.

Usage:
  python3 -m factory.gate raw_data/unpacked/merif_tasks/CadTasks-main/in-band/cad-drawing-md36271 \
    --env modal --out-dir runs/gates
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def resolve_harbor_bin() -> str | None:
    found = shutil.which("harbor")
    if found:
        return found
    local_bin = Path.home() / ".local/bin/harbor"
    if local_bin.is_file():
        return str(local_bin)
    return None


def _read_trial_results(jobs_dir: Path) -> list[dict[str, Any]]:
    """Read trial-level Harbor result.json files from the newest job folder."""
    job_dirs = sorted(
        (p for p in jobs_dir.iterdir() if p.is_dir() and (p / "result.json").is_file()),
        key=lambda p: p.name,
    )
    if not job_dirs:
        return []
    latest_job = job_dirs[-1]
    trials: list[dict[str, Any]] = []
    for p in sorted(latest_job.rglob("result.json")):
        if p.parent == latest_job:
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if "trial_name" not in data:
            continue
        exc = data.get("exception_info")
        vr = data.get("verifier_result") or {}
        rewards = vr.get("rewards") or {}
        # Harbor sets reward_valid explicitly or signals invalidity via exception_info / empty rewards
        reward_valid = bool(
            data.get("reward_valid", (exc is None and isinstance(rewards, dict) and "reward" in rewards))
        )
        raw_reward = rewards.get("reward") if reward_valid else None
        trials.append({
            "trial_name": data.get("trial_name"),
            "task_checksum": data.get("task_checksum"),
            "reward_valid": reward_valid,
            "reward": float(raw_reward) if raw_reward is not None else None,
            "exception_type": (exc or {}).get("exception_type"),
            "exception_message": (exc or {}).get("exception_message"),
            "trial_dir": str(p.parent),
        })
    return trials


def _run_harbor_agent(
    harbor_bin: str,
    task_dir: Path,
    agent: str,
    n_samples: int,
    jobs_dir: Path,
    env_backend: str,
    n_concurrent: int,
    verifier_envs: list[str],
) -> int:
    jobs_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        harbor_bin,
        "run",
        "--path",
        str(task_dir.parent),
        "--include-task-name",
        task_dir.name,
        "--agent",
        agent,
        "--env",
        env_backend,
        "--jobs-dir",
        str(jobs_dir),
        "--n-samples",
        str(n_samples),
        "--n-concurrent",
        str(n_concurrent),
    ]
    for ve in verifier_envs:
        cmd.extend(["--ve", ve])
    proc = subprocess.run(cmd)
    return proc.returncode


def _run_probes(
    harbor_bin: str,
    task_dir: Path,
    probes_out_dir: Path,
    env_backend: str,
    verifier_envs: list[str],
    default_shortcut_cap: float = 0.10,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Run probes/probes.json inside Harbor by staging a temporary task copy per probe."""
    probes_file = task_dir / "probes/probes.json"
    if not probes_file.is_file():
        return [], []

    raw = json.loads(probes_file.read_text(encoding="utf-8"))
    probe_list = raw.get("probes") if isinstance(raw, dict) else raw
    if not isinstance(probe_list, list):
        return [], ["probes/probes.json must be a list or contain a 'probes' list"]

    results: list[dict[str, Any]] = []
    reasons: list[str] = []

    for probe in probe_list:
        if not isinstance(probe, dict):
            continue
        name = str(probe.get("name") or "unnamed")
        script_rel = str(probe.get("script") or "")
        script_path = task_dir / script_rel
        if not script_rel or not script_path.is_file():
            reasons.append(f"probe '{name}': script missing ({script_rel!r})")
            results.append({"name": name, "passed": False, "error": "missing_script"})
            continue

        # Support max_reward (shortcut cap) or expect (numeric max or "fail"/"pass")
        max_reward = probe.get("max_reward")
        expect = probe.get("expect")
        if max_reward is None:
            if isinstance(expect, (int, float)):
                max_reward = float(expect)
            elif str(expect).lower() == "fail":
                max_reward = default_shortcut_cap
            elif str(expect).lower() == "pass":
                max_reward = None  # expects pass (>= 1.0)
            else:
                max_reward = default_shortcut_cap

        with tempfile.TemporaryDirectory(prefix=f"probe_{name}_") as tmp:
            staged_parent = Path(tmp)
            staged_task = staged_parent / task_dir.name
            shutil.copytree(task_dir, staged_task, ignore=shutil.ignore_patterns("trials", "__pycache__"))
            sol_sh = staged_task / "solution/solve.sh"
            sol_sh.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(script_path, sol_sh)
            sol_sh.chmod(0o755)

            p_jobs = probes_out_dir / name
            rc = _run_harbor_agent(harbor_bin, staged_task, "oracle", 1, p_jobs, env_backend, 1, verifier_envs)
            trials = _read_trial_results(p_jobs)

        if rc != 0 or not trials or not trials[0]["reward_valid"]:
            reasons.append(f"probe '{name}' errored or reward invalid (rc={rc})")
            results.append({"name": name, "passed": False, "reward": None, "why": probe.get("why", "")})
            continue

        rew = float(trials[0]["reward"] or 0.0)
        if max_reward is not None:
            ok = rew <= float(max_reward) + 1e-9
            if not ok:
                reasons.append(f"shortcut probe '{name}' scored {rew:.3f} > cap {max_reward:.3f}")
        else:
            ok = rew >= 1.0
            if not ok:
                reasons.append(f"positive probe '{name}' scored {rew:.3f} < 1.0")
        results.append({
            "name": name,
            "passed": ok,
            "reward": rew,
            "max_reward": max_reward,
            "expect": expect,
            "why": probe.get("why", ""),
        })

    return results, reasons


def gate_task(
    task_dir: Path,
    out_dir: Path,
    env_backend: str,
    oracle_k: int,
    pass_threshold: float,
    verifier_envs: list[str],
    run_probes: bool = True,
) -> dict[str, Any]:
    harbor_bin = resolve_harbor_bin()
    if harbor_bin is None:
        raise SystemExit("ERROR: `harbor` CLI not found on PATH or ~/.local/bin/harbor.")

    task_out = out_dir / task_dir.name
    oracle_dir = task_out / "oracle"
    nop_dir = task_out / "nop"

    print(f"\n[GATE] {task_dir.name} | Oracle x{oracle_k} + NOP x1 on {env_backend}")
    oracle_rc = _run_harbor_agent(
        harbor_bin, task_dir, "oracle", oracle_k, oracle_dir, env_backend, min(oracle_k, 5), verifier_envs
    )
    nop_rc = _run_harbor_agent(
        harbor_bin, task_dir, "nop", 1, nop_dir, env_backend, 1, verifier_envs
    )

    oracle_trials = _read_trial_results(oracle_dir)
    nop_trials = _read_trial_results(nop_dir)

    oracle_valid = [t for t in oracle_trials if t["reward_valid"]]
    oracle_passed = [t for t in oracle_valid if (t["reward"] or 0.0) >= pass_threshold]
    nop_valid = [t for t in nop_trials if t["reward_valid"]]
    nop_failed = [t for t in nop_valid if (t["reward"] or 0.0) < pass_threshold]

    checksums = {t["task_checksum"] for t in oracle_trials + nop_trials if t.get("task_checksum")}
    task_checksum = next(iter(checksums)) if len(checksums) == 1 else None

    reasons: list[str] = []
    if oracle_rc != 0:
        reasons.append(f"oracle harbor exit code {oracle_rc}")
    if len(oracle_trials) < oracle_k:
        reasons.append(f"expected {oracle_k} oracle trials, got {len(oracle_trials)}")
    if len(oracle_valid) != len(oracle_trials):
        reasons.append(f"{len(oracle_trials) - len(oracle_valid)} oracle trial(s) invalid")
    if len(oracle_passed) < oracle_k:
        reasons.append(f"oracle passed {len(oracle_passed)}/{oracle_k} (need {oracle_k}/{oracle_k})")

    if nop_rc != 0:
        reasons.append(f"nop harbor exit code {nop_rc}")
    if len(nop_trials) < 1:
        reasons.append("missing nop trial")
    if len(nop_valid) != len(nop_trials):
        reasons.append("nop trial invalid (verifier error)")
    if len(nop_failed) < 1:
        reasons.append("nop trial PASSED (broken/trivial verifier!)")

    probe_results: list[dict[str, Any]] = []
    if run_probes and (task_dir / "probes/probes.json").is_file():
        probe_results, probe_reasons = _run_probes(
            harbor_bin, task_dir, task_out / "probes", env_backend, verifier_envs
        )
        reasons.extend(probe_reasons)

    shortcut_rewards = [
        p["reward"] for p in probe_results if p.get("max_reward") is not None and p.get("reward") is not None
    ]
    best_shortcut = max(shortcut_rewards) if shortcut_rewards else None

    passed = len(reasons) == 0
    report = {
        "task_id": task_dir.name,
        "task_path": str(task_dir),
        "task_checksum": task_checksum,
        "gated_at": datetime.now(timezone.utc).isoformat(),
        "env": env_backend,
        "pass_threshold": pass_threshold,
        "passed": passed,
        "failure_reasons": reasons,
        "best_shortcut_reward": best_shortcut,
        "probes": probe_results,
        "oracle": {
            "requested": oracle_k,
            "recorded": len(oracle_trials),
            "valid": len(oracle_valid),
            "passed": len(oracle_passed),
            "trials": oracle_trials,
        },
        "nop": {
            "requested": 1,
            "recorded": len(nop_trials),
            "valid": len(nop_valid),
            "failed_as_expected": len(nop_failed),
            "trials": nop_trials,
        },
    }
    task_out.mkdir(parents=True, exist_ok=True)
    gate_path = task_out / "gate.json"
    gate_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    status = "PASS" if passed else "FAIL"
    print(f"[GATE {status}] {task_dir.name} -> {gate_path}")
    for r in reasons:
        print(f"  [ERR] {r}")
    return report


def find_tasks(target: Path) -> list[Path]:
    if (target / "task.toml").exists():
        return [target]
    return sorted(p.parent for p in target.rglob("task.toml"))


def main():
    ap = argparse.ArgumentParser(description="Two-sided behavioral Harbor ship gate (Oracle x5 + NOP x1)")
    ap.add_argument("target", type=Path, help="Task directory or benchmark folder")
    ap.add_argument("--out-dir", type=Path, default=Path("runs/gates"), help="Output directory for gate artifacts")
    ap.add_argument("--env", default="modal", choices=["docker", "modal", "daytona"], help="Harbor container backend")
    ap.add_argument("--oracle-k", type=int, default=5, help="Number of oracle runs required (default: 5)")
    ap.add_argument("--pass-threshold", type=float, default=1.0, help="Reward threshold for pass")
    ap.add_argument("--ve", action="append", default=[], help="Verifier env var KEY=VAL (repeatable)")
    args = ap.parse_args()

    tasks = find_tasks(args.target)
    if not tasks:
        raise SystemExit(f"No task.toml found under {args.target}")

    all_ok = True
    for t in tasks:
        rep = gate_task(t, args.out_dir, args.env, args.oracle_k, args.pass_threshold, args.ve)
        if not rep["passed"]:
            all_ok = False

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
