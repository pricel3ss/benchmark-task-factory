#!/usr/bin/env python3
"""
Cross-Lab Frontier Calibration Runner & Diagnostic Report Generator.

Implements hardened Harbor 0.28+ scoring and statistical hygiene:
  - Strict trial validity: PASS / FAIL (reward_valid=true) vs INVALID (excluded
    from pass-rate denominator, always shown as `passes/scored (+N invalid)`).
    Zero raw reward.json fallback; verifier-class errors fail loudly (exit != 0).
  - Per-model Beta(passes+1, fails+1) posterior verdicts (`HARD`, `IN-BAND`,
    `SATURATED`, or `INCONCLUSIVE` unless a region holds >= 80% posterior mass).
  - Benchmark-level paired bootstrap over tasks (95% CI) instead of noisy
    per-task max-min spread or unclustered Wilson intervals.
  - Unbiased fixed `pass^3` estimator C(passes, 3) / C(n, 3) when n >= 3.
  - Agent-only execution time, OpenRouter price-table cost fallback, hard
    `--budget-usd` stop-loss, `--timeout-cap-sec`, `--effort`, and `--ve`.
  - Checksum & run-condition manifest preventing mixing across task versions.

Usage:
  # Fast 6-rollout smoke test with hard $30 cap
  python3 -m factory.calibrate \
    --tasks-dir raw_data/unpacked/merif_tasks/CadTasks-main/in-band \
    --include-tasks cad-drawing-md36271 \
    --out-dir runs/merif-smoke-v1 \
    --env modal --k 1 --budget-usd 30
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_MODELS: dict[str, dict[str, Any]] = {
    "neon": {
        "label": "Gemini 4 Neon",
        "provider": "google",
        "model": "openrouter/google/gemini-4-neon",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "carbon": {
        "label": "Gemini 4 Carbon",
        "provider": "google",
        "model": "openrouter/google/gemini-4-carbon",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "openai": {
        "label": "OpenAI GPT-6.2 Astra (High)",
        "provider": "openai",
        "model": "openrouter/openai/gpt-6.2-astra",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "openai-low": {
        "label": "OpenAI GPT-6.2 Sol (Low-Cost)",
        "provider": "openai",
        "model": "openrouter/openai/gpt-6.2-sol",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "anthropic": {
        "label": "Anthropic Claude Fable 5.2 (High)",
        "provider": "anthropic",
        "model": "openrouter/anthropic/claude-fable-5.2",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "anthropic-low": {
        "label": "Anthropic Claude Sonnet 5.5 (Low-Cost)",
        "provider": "anthropic",
        "model": "openrouter/anthropic/claude-sonnet-5.5",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "muse": {
        "label": "Meta Muse Wonder",
        "provider": "meta",
        "model": "openrouter/meta/muse-wonder",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "grok": {
        "label": "xAI Grok 4.7",
        "provider": "xai",
        "model": "openrouter/x-ai/grok-4.7",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
}

EXTRA_PRESETS: dict[str, dict[str, Any]] = {
    "opus": {
        "label": "Anthropic Claude Opus 5.5",
        "provider": "anthropic",
        "model": "openrouter/anthropic/claude-opus-5.5",
        "agent": "opencode",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "openai-codex": {
        "label": "OpenAI GPT-6.2 Astra (Codex CLI via OpenRouter)",
        "provider": "openai",
        "model": "openai/gpt-6.2-astra",
        "agent": "codex",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_name": "OPENROUTER_API_KEY",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
    "anthropic-cc": {
        "label": "Anthropic Claude Fable 5.2 (Claude Code via OpenRouter)",
        "provider": "anthropic",
        "model": "anthropic/claude-fable-5.2",
        "agent": "claude-code",
        "base_url": "https://openrouter.ai/api",
        "api_key_name": "OPENROUTER_API_KEY",
        "allow_hosts": ["openrouter.ai"],
        "effort": "high",
        "agent_kwargs": {},
    },
}

# Fallback OpenRouter $/1M tokens (input, cache_read_est, output) when harness omits cost_usd
PRICE_PER_M: dict[str, tuple[float, float, float]] = {
    "google/gemini-4-neon": (3.0, 0.30, 15.0),
    "google/gemini-4-carbon": (4.0, 0.40, 20.0),
    "openai/gpt-6.2-astra": (8.0, 0.80, 40.0),
    "openai/gpt-6.2-sol": (2.0, 0.20, 10.0),
    "anthropic/claude-fable-5.2": (8.0, 0.80, 40.0),
    "anthropic/claude-opus-5.5": (4.0, 0.40, 20.0),
    "anthropic/claude-sonnet-5.5": (2.0, 0.20, 10.0),
    "meta/muse-wonder": (4.0, 0.40, 20.0),
    "x-ai/grok-4.7": (2.0, 0.20, 6.0),
}

VERIFIER_EXCEPTIONS = {
    "VerifierOutputParseError",
    "RewardFileNotFoundError",
    "VerifierTimeoutError",
    "VerifierExecutionError",
}
HARNESS_EXCEPTIONS = {
    "AgentSetupError",
    "NonZeroAgentExitCodeError",
    "AgentAuthenticationError",
}


@dataclass
class TrialRecord:
    task_id: str
    task_checksum: str
    model_alias: str
    agent_name: str
    agent_version: str
    model_name: str
    effort: str
    trial_name: str
    outcome: str  # PASS | FAIL | INVALID
    invalid_class: str  # "" | VERIFIER | HARNESS | INFRA
    reward_valid: bool
    reward: float | None
    partial: float | None
    cost_usd: float | None
    cost_source: str  # reported | estimated | none
    input_tokens: int | None
    cache_tokens: int | None
    output_tokens: int | None
    agent_duration_sec: float | None
    exception_type: str
    trial_dir: str


def load_dotenv(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def find_tasks(target: Path, include_tasks: list[str] | None = None) -> list[Path]:
    if (target / "task.toml").exists():
        tasks = [target]
    else:
        tasks = sorted(p.parent for p in target.rglob("task.toml"))
    if include_tasks:
        wanted = set(include_tasks)
        tasks = [t for t in tasks if t.name in wanted]
    return tasks


def load_models(models_file: Path | None, selected: list[str] | None) -> dict[str, dict[str, Any]]:
    catalog = {**DEFAULT_MODELS, **EXTRA_PRESETS}
    if models_file:
        custom = json.loads(models_file.read_text(encoding="utf-8"))
        catalog.update(custom)
    if selected:
        missing = [m for m in selected if m not in catalog]
        if missing:
            raise SystemExit(f"Unknown model alias(es): {missing}. Available: {sorted(catalog.keys())}")
        return {m: catalog[m] for m in selected}
    return dict(DEFAULT_MODELS)


def resolve_harbor_bin() -> str | None:
    found = shutil.which("harbor")
    if found:
        return found
    local_bin = Path.home() / ".local/bin/harbor"
    if local_bin.is_file():
        return str(local_bin)
    return None


def _estimate_cost(model_name: str, n_in: int | None, n_cache: int | None, n_out: int | None) -> float | None:
    if n_in is None and n_out is None:
        return None
    slug = model_name.removeprefix("openrouter/")
    prices = PRICE_PER_M.get(slug)
    if not prices:
        return None
    p_in, p_cache, p_out = prices
    cache = n_cache or 0
    uncached = max(0, (n_in or 0) - cache)
    return (uncached * p_in + cache * p_cache + (n_out or 0) * p_out) / 1e6


def _classify_exception(exc_type: str) -> str:
    if not exc_type:
        return "INFRA"
    if exc_type in VERIFIER_EXCEPTIONS or "Verifier" in exc_type or "Reward" in exc_type:
        return "VERIFIER"
    if exc_type in HARNESS_EXCEPTIONS or "Agent" in exc_type:
        return "HARNESS"
    return "INFRA"


def _duration_from_span(obj: dict[str, Any] | None) -> float | None:
    if not isinstance(obj, dict):
        return None
    s, e = obj.get("started_at"), obj.get("finished_at")
    if not s or not e:
        return None
    try:
        t0 = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        t1 = datetime.fromisoformat(str(e).replace("Z", "+00:00"))
        return max(0.0, (t1 - t0).total_seconds())
    except Exception:
        return None


def _beta_cdf(x: float, a: int, b: int, steps: int = 200) -> float:
    """Numerical Beta(a, b) CDF via Simpson's rule (zero external dependencies)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_norm = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)

    def pdf(t: float) -> float:
        if t <= 0.0:
            return 0.0 if a > 1 else math.exp(log_norm)
        if t >= 1.0:
            return 0.0 if b > 1 else math.exp(log_norm)
        return math.exp(log_norm + (a - 1) * math.log(t) + (b - 1) * math.log(1.0 - t))

    n = steps if steps % 2 == 0 else steps + 1
    h = x / n
    total = pdf(0.0) + pdf(x)
    for i in range(1, n):
        total += (4.0 if i % 2 == 1 else 2.0) * pdf(i * h)
    return min(1.0, max(0.0, total * h / 3.0))


def beta_credible_interval_95(passes: int, n: int) -> tuple[float, float]:
    """95% equal-tailed credible interval for Beta(passes+1, fails+1) via bisection."""
    if n <= 0:
        return (0.0, 1.0)
    a, b = passes + 1, (n - passes) + 1

    def inv(q: float) -> float:
        lo, hi = 0.0, 1.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if _beta_cdf(mid, a, b) < q:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    return (inv(0.025), inv(0.975))


def beta_band_verdict(passes: int, scored: int, invalid: int) -> tuple[str, float]:
    """
    Per-model posterior band verdict using Beta(passes+1, fails+1).
    Requires >= 80% posterior mass in one region (<20%, 20-70%, >70%) to call a verdict;
    otherwise returns INCONCLUSIVE. Returns NOT MEASURED if >20% trials invalid.
    """
    total = scored + invalid
    if total == 0 or (total > 0 and invalid / total > 0.20) or scored == 0:
        return ("NOT MEASURED", 0.0)
    a, b = passes + 1, (scored - passes) + 1
    p_hard = _beta_cdf(0.20, a, b)
    p_sat = 1.0 - _beta_cdf(0.70, a, b)
    p_in = max(0.0, 1.0 - p_hard - p_sat)
    best_label, best_prob = max(
        [("HARD (<20%)", p_hard), ("IN-BAND (20-70%)", p_in), ("SATURATED (>70%)", p_sat)],
        key=lambda kv: kv[1],
    )
    if best_prob >= 0.80:
        return (best_label, best_prob)
    return ("INCONCLUSIVE", best_prob)


def unbiased_pass_pow_k(passes: int, n: int, k: int = 3) -> float | None:
    if n < k:
        return None
    return math.comb(passes, k) / math.comb(n, k)


def paired_task_bootstrap(
    task_rates_a: list[float],
    task_rates_b: list[float] | None = None,
    n_boot: int = 2000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Clustered bootstrap over tasks (resamples tasks with replacement)."""
    m = len(task_rates_a)
    if m == 0:
        return (0.0, 0.0, 0.0)
    rng = random.Random(seed)
    vals = [
        (task_rates_a[i] - task_rates_b[i]) if task_rates_b is not None else task_rates_a[i]
        for i in range(m)
    ]
    point = sum(vals) / m
    if m == 1:
        return (point, point, point)
    samples = []
    for _ in range(n_boot):
        s = sum(vals[rng.randrange(m)] for _ in range(m)) / m
        samples.append(s)
    samples.sort()
    return (point, samples[int(0.025 * n_boot)], samples[int(0.975 * n_boot)])


def build_harbor_cmd(
    harbor_bin: str,
    dataset_dir: Path,
    include_tasks: list[str] | None,
    model_cfg: dict[str, Any],
    jobs_dir: Path,
    env_backend: str,
    n_samples: int,
    n_concurrent: int,
    agent_timeout_multiplier: float | None,
    verifier_envs: list[str],
) -> list[str]:
    cmd = [
        harbor_bin,
        "run",
        "--path",
        str(dataset_dir),
        "--agent",
        str(model_cfg.get("agent", "opencode")),
        "--model",
        str(model_cfg["model"]),
        "--env",
        env_backend,
        "--jobs-dir",
        str(jobs_dir),
        "--n-samples",
        str(n_samples),
        "--n-concurrent",
        str(n_concurrent),
        "--max-retries",
        "2",
    ]
    for tid in include_tasks or []:
        cmd.extend(["--include-task-name", tid])
    for host in model_cfg.get("allow_hosts") or []:
        cmd.extend(["--allow-agent-host", str(host)])
    if model_cfg.get("base_url"):
        cmd.extend(["--base-url", str(model_cfg["base_url"])])
    if model_cfg.get("api_key_name"):
        cmd.extend(["--api-key-name", str(model_cfg["api_key_name"])])
    if model_cfg.get("effort"):
        cmd.extend(["--effort", str(model_cfg["effort"])])
    if agent_timeout_multiplier is not None:
        cmd.extend(["--agent-timeout-multiplier", str(agent_timeout_multiplier)])
    for ve in verifier_envs:
        cmd.extend(["--ve", ve])
    for k, v in (model_cfg.get("agent_kwargs") or {}).items():
        cmd.extend(["--agent-kwarg", f"{k}={v}"])
    return cmd


def _detect_provider_safety_abort(trial_dir: Path, exc_type: str) -> bool:
    """Detect mid-trajectory provider 403 SAFETY / content_policy_violation aborts."""
    if exc_type != "NonZeroAgentExitCodeError":
        return False
    log_p = trial_dir / "agent/opencode.txt"
    if not log_p.is_file():
        return False
    try:
        size = log_p.stat().st_size
        with log_p.open("rb") as fh:
            if size > 8192:
                fh.seek(size - 8192)
            tail = fh.read().decode("utf-8", errors="replace")
    except Exception:
        return False
    return (
        "content_policy_violation" in tail
        or '"message":"SAFETY"' in tail
        or '\\"message\\":\\"SAFETY\\"' in tail
    )


def _extract_missed_items(trial_dir: Path) -> list[dict[str, Any]]:
    """Extract per-key or per-gate misses from reward_detail.json or grade.json for Rule 7 HOLD audits."""
    items: list[dict[str, Any]] = []
    detail_p = trial_dir / "verifier/reward_detail.json"
    if detail_p.is_file():
        try:
            d = json.loads(detail_p.read_text(encoding="utf-8"))
            for row in d.get("rows") or d.get("sample_failures") or []:
                if isinstance(row, dict) and not row.get("hit", False):
                    name = str(row.get("name") or row.get("point") or row.get("id") or "")
                    if name:
                        items.append({"key": name, "submitted": row.get("submitted")})
        except Exception:
            pass
    grade_p = trial_dir / "verifier/grade.json"
    if grade_p.is_file() and not items:
        try:
            g = json.loads(grade_p.read_text(encoding="utf-8"))
            for gname, gdata in (g.get("gates") or {}).items():
                if isinstance(gdata, dict) and not gdata.get("passed"):
                    for fid in gdata.get("failed_ids") or [gname]:
                        items.append({"key": str(fid), "submitted": None})
        except Exception:
            pass
    return items


def _parse_trial_dir(trial_dir: Path, alias: str, pass_threshold: float) -> TrialRecord | None:
    """Strictly parse Harbor 0.28 trial result.json (NO raw reward.json fallback)."""
    res_path = trial_dir / "result.json"
    if not res_path.is_file():
        return None
    try:
        data = json.loads(res_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if "trial_name" not in data:
        return None

    raw_task = str(data.get("task_name") or trial_dir.name.split("__")[0])
    task_id = raw_task.split("/")[-1]
    checksum = str(data.get("task_checksum") or "unknown")

    agent_info = data.get("agent_info") or {}
    cfg_agent = (data.get("config") or {}).get("agent") or {}
    agent_name = str(agent_info.get("name") or cfg_agent.get("name") or "unknown")
    agent_ver = str(agent_info.get("version") or "unknown")
    model_name = str(
        (agent_info.get("model_info") or {}).get("name")
        or cfg_agent.get("model_name")
        or "unknown"
    )
    effort = str((cfg_agent.get("kwargs") or {}).get("reasoning_effort") or cfg_agent.get("effort") or "default")

    exc = data.get("exception_info") or {}
    exc_type = str(exc.get("exception_type") or "")

    vr = data.get("verifier_result") or {}
    rewards = vr.get("rewards") if isinstance(vr.get("rewards"), dict) else {}

    # Catch mid-run provider safety aborts before trusting a 0.0 grade on an unfinished workspace
    if _detect_provider_safety_abort(trial_dir, exc_type):
        reward_valid = False
        reward = None
        partial = None
        outcome = "INVALID"
        invalid_class = "PROVIDER_SAFETY_ABORT"
    else:
        # Detect harmless Bun/Node EPIPE at opencode shutdown AFTER clean final step_finish ("reason":"stop")
        harmless_epipe = False
        if exc_type == "NonZeroAgentExitCodeError" and isinstance(rewards.get("reward"), (int, float)):
            op_log = trial_dir / "agent/opencode.txt"
            if op_log.is_file():
                try:
                    otxt = op_log.read_text(encoding="utf-8", errors="ignore")
                    if (
                        '"reason":"stop"' in otxt
                        and "EPIPE: broken pipe" in otxt
                        and '"code":402' not in otxt
                        and "in_flight_budget_exhausted" not in otxt
                    ):
                        harmless_epipe = True
                except Exception:
                    pass

        # Harbor's own validity signal: explicit reward_valid when present, else no fatal exception + numeric reward in verifier_result
        if "reward_valid" in data:
            reward_valid = bool(data["reward_valid"]) or harmless_epipe
        else:
            reward_valid = (
                exc_type == "" or "AgentTimeout" in exc_type or harmless_epipe
            ) and isinstance(rewards.get("reward"), (int, float))

        if reward_valid and isinstance(rewards.get("reward"), (int, float)):
            reward = float(rewards["reward"])
            raw_partial = rewards.get("partial_score", rewards.get("partial", reward))
            partial = float(raw_partial) if isinstance(raw_partial, (int, float)) else reward
            outcome = "PASS" if reward >= pass_threshold else "FAIL"
            invalid_class = ""
        else:
            reward = None
            partial = None
            outcome = "INVALID"
            invalid_class = _classify_exception(exc_type)

    ar = data.get("agent_result") or {}
    n_in = int(ar["n_input_tokens"]) if isinstance(ar.get("n_input_tokens"), (int, float)) else None
    n_cache = int(ar["n_cache_tokens"]) if isinstance(ar.get("n_cache_tokens"), (int, float)) else None
    n_out = int(ar["n_output_tokens"]) if isinstance(ar.get("n_output_tokens"), (int, float)) else None
    if isinstance(ar.get("cost_usd"), (int, float)):
        cost_usd = float(ar["cost_usd"])
        cost_source = "reported"
    else:
        cost_usd = _estimate_cost(model_name, n_in, n_cache, n_out)
        cost_source = "estimated" if cost_usd is not None else "none"

    agent_dur = _duration_from_span(data.get("agent_execution"))
    if agent_dur is None:
        agent_dur = _duration_from_span(data)

    return TrialRecord(
        task_id=task_id,
        task_checksum=checksum,
        model_alias=alias,
        agent_name=agent_name,
        agent_version=agent_ver,
        model_name=model_name,
        effort=effort,
        trial_name=str(data.get("trial_name")),
        outcome=outcome,
        invalid_class=invalid_class,
        reward_valid=reward_valid,
        reward=reward,
        partial=partial,
        cost_usd=cost_usd,
        cost_source=cost_source,
        input_tokens=n_in,
        cache_tokens=n_cache,
        output_tokens=n_out,
        agent_duration_sec=agent_dur,
        exception_type=exc_type,
        trial_dir=str(trial_dir),
    )


def collect_trials(
    out_dir: Path,
    task_ids: list[str],
    models: dict[str, dict[str, Any]],
    pass_threshold: float,
    all_jobs: bool = False,
) -> tuple[list[TrialRecord], int, list[str]]:
    """Collect trials from latest job folder per model (or all jobs if --all-jobs)."""
    records: list[TrialRecord] = []
    unmatched_count = 0
    job_ids_used: list[str] = []
    wanted = set(task_ids)

    for alias in models:
        model_dir = out_dir / alias
        if not model_dir.exists():
            continue
        job_dirs = sorted(
            (p for p in model_dir.iterdir() if p.is_dir() and (p / "result.json").is_file()),
            key=lambda p: p.name,
        )
        if not job_dirs:
            # Support flat trial folders (e.g., vendor trial directories)
            scan_roots = [model_dir]
        else:
            scan_roots = job_dirs if all_jobs else [job_dirs[-1]]
            job_ids_used.extend(f"{alias}/{p.name}" for p in scan_roots)

        for root in scan_roots:
            for res_file in sorted(root.rglob("result.json")):
                rec = _parse_trial_dir(res_file.parent, alias, pass_threshold)
                if rec is None:
                    continue
                if wanted and rec.task_id not in wanted:
                    unmatched_count += 1
                    continue
                records.append(rec)

    return records, unmatched_count, job_ids_used


def check_gate_status(tasks: list[Path], gates_dir: Path) -> list[str]:
    missing_or_failed: list[str] = []
    for t in tasks:
        gp = gates_dir / t.name / "gate.json"
        if not gp.is_file():
            missing_or_failed.append(f"{t.name}: missing {gp}")
            continue
        try:
            g = json.loads(gp.read_text(encoding="utf-8"))
        except Exception as e:
            missing_or_failed.append(f"{t.name}: unreadable gate.json ({e})")
            continue
        if not g.get("passed"):
            missing_or_failed.append(f"{t.name}: gate FAILED ({'; '.join(g.get('failure_reasons') or [])})")
    return missing_or_failed


def compute_consensus_holds(
    trials: list[TrialRecord],
    models: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Rule 7: flag any scored key/gate missed by 2+ distinct model families."""
    # Map (task_id, key) -> {provider_family: set(model_aliases)}
    misses: dict[tuple[str, str], dict[str, set[str]]] = {}
    for tr in trials:
        if tr.outcome != "FAIL":
            continue
        fam = str((models.get(tr.model_alias) or {}).get("provider") or tr.model_alias)
        for item in _extract_missed_items(Path(tr.trial_dir)):
            k = (tr.task_id, item["key"])
            misses.setdefault(k, {}).setdefault(fam, set()).add(tr.model_alias)
    holds = []
    for (tid, key_name), fam_map in sorted(misses.items()):
        if len(fam_map) >= 2:
            holds.append({
                "task_id": tid,
                "key": key_name,
                "families": sorted(fam_map.keys()),
                "models": sorted(m for ms in fam_map.values() for m in ms),
                "action": "HOLD: re-derive from environment/ inputs alone",
            })
    return holds


def read_world_map(tasks: list[Path]) -> dict[str, str]:
    """Read metadata.world_id from each task.toml (defaults to task folder name)."""
    from factory.verify import parse_toml
    wmap: dict[str, str] = {}
    for t in tasks:
        wid = t.name
        tp = t / "task.toml"
        if tp.is_file():
            try:
                cfg = parse_toml(tp.read_text(encoding="utf-8"))
                meta = cfg.get("metadata") if isinstance(cfg.get("metadata"), dict) else {}
                if meta.get("world_id"):
                    wid = str(meta["world_id"])
            except Exception:
                pass
        wmap[t.name] = wid
    return wmap


def summarize_and_write_reports(
    out_dir: Path,
    task_ids: list[str],
    world_map: dict[str, str],
    models: dict[str, dict[str, Any]],
    trials: list[TrialRecord],
    unmatched_count: int,
    job_ids_used: list[str],
    focus_model: str,
    incomplete_models: list[str],
) -> tuple[Path, bool]:
    out_dir.mkdir(parents=True, exist_ok=True)

    # Check for mixed checksums on the same task
    checksum_by_task: dict[str, set[str]] = {}
    for tr in trials:
        if tr.task_checksum and tr.task_checksum != "unknown":
            checksum_by_task.setdefault(tr.task_id, set()).add(tr.task_checksum)
    mixed_checksums = {tid: sorted(cs) for tid, cs in checksum_by_task.items() if len(cs) > 1}

    verifier_errors = [t for t in trials if t.invalid_class == "VERIFIER"]

    by_mt: dict[tuple[str, str], list[TrialRecord]] = {}
    for tr in trials:
        by_mt.setdefault((tr.model_alias, tr.task_id), []).append(tr)

    model_summary: dict[str, dict[str, Any]] = {}
    per_model_task_rates: dict[str, dict[str, float]] = {}

    for alias, cfg in models.items():
        m_trials = [t for t in trials if t.model_alias == alias]
        scored = [t for t in m_trials if t.outcome in ("PASS", "FAIL")]
        invalid = [t for t in m_trials if t.outcome == "INVALID"]

        task_rates_map: dict[str, float] = {}
        pass3_vals: list[float] = []
        for tid in task_ids:
            cell = by_mt.get((alias, tid), [])
            c_scored = [t for t in cell if t.outcome in ("PASS", "FAIL")]
            c_inv = [t for t in cell if t.outcome == "INVALID"]
            c_tot = len(c_scored) + len(c_inv)
            if c_scored and (c_tot == 0 or len(c_inv) / c_tot <= 0.20):
                p = sum(1 for t in c_scored if t.outcome == "PASS")
                task_rates_map[tid] = p / len(c_scored)
                p3 = unbiased_pass_pow_k(p, len(c_scored), 3)
                if p3 is not None:
                    pass3_vals.append(p3)

        per_model_task_rates[alias] = task_rates_map
        pt, ci_lo, ci_hi = paired_task_bootstrap(list(task_rates_map.values()))

        costs = [t.cost_usd for t in m_trials if t.cost_usd is not None]
        toks = [t.output_tokens for t in m_trials if t.output_tokens is not None]
        durs = [t.agent_duration_sec for t in m_trials if t.agent_duration_sec is not None]
        cost_sources = sorted({t.cost_source for t in m_trials if t.cost_source != "none"})

        model_summary[alias] = {
            "label": cfg["label"],
            "model": cfg["model"],
            "agent": cfg.get("agent", "opencode"),
            "effort": cfg.get("effort", "default"),
            "scored_trials": len(scored),
            "invalid_trials": len(invalid),
            "tasks_measured": len(task_rates_map),
            "task_mean_pass_at_1": round(pt, 4) if task_rates_map else None,
            "bootstrap_ci_95": [round(ci_lo, 4), round(ci_hi, 4)] if task_rates_map else None,
            "pass_pow_3": round(sum(pass3_vals) / len(pass3_vals), 4) if pass3_vals else None,
            "total_cost_usd": round(sum(costs), 4) if costs else None,
            "avg_cost_usd": round(sum(costs) / len(costs), 4) if costs else None,
            "cost_source": "/".join(cost_sources) or "none",
            "avg_output_tokens": round(sum(toks) / len(toks), 1) if toks else None,
            "avg_agent_sec": round(sum(durs) / len(durs), 1) if durs else None,
        }

    # Build per-task, per-model cell verdicts
    task_rows = []
    for tid in task_ids:
        cells = {}
        for alias in models:
            cell = by_mt.get((alias, tid), [])
            c_scored = [t for t in cell if t.outcome in ("PASS", "FAIL")]
            c_inv = [t for t in cell if t.outcome == "INVALID"]
            p = sum(1 for t in c_scored if t.outcome == "PASS")
            verdict, post_prob = beta_band_verdict(p, len(c_scored), len(c_inv))
            lo, hi = beta_credible_interval_95(p, len(c_scored)) if c_scored else (0.0, 1.0)
            cells[alias] = {
                "passes": p,
                "scored": len(c_scored),
                "invalid": len(c_inv),
                "ci_95": [round(lo, 3), round(hi, 3)] if c_scored else None,
                "verdict": verdict,
                "posterior_share": round(post_prob, 3),
            }
        task_rows.append({"task_id": tid, "cells": cells})

    # Paired bootstrap comparison vs focus_model across shared measured tasks
    paired_diffs = []
    if focus_model in per_model_task_rates:
        fm_map = per_model_task_rates[focus_model]
        for alias in models:
            if alias == focus_model:
                continue
            shared = sorted(set(fm_map) & set(per_model_task_rates[alias]))
            if not shared:
                continue
            diff_pt, diff_lo, diff_hi = paired_task_bootstrap(
                [per_model_task_rates[alias][t] for t in shared],
                [fm_map[t] for t in shared],
            )
            paired_diffs.append({
                "peer": alias,
                "shared_tasks": len(shared),
                "peer_minus_focus": round(diff_pt, 4),
                "ci_95": [round(diff_lo, 4), round(diff_hi, 4)],
            })

    has_fatal_issues = bool(verifier_errors or mixed_checksums or incomplete_models)
    consensus_holds = compute_consensus_holds(trials, models)
    unique_worlds = sorted({world_map.get(tid, tid) for tid in task_ids})

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "focus_model": focus_model,
        "status": "INCOMPLETE_OR_INVALID" if has_fatal_issues else "OK",
        "worlds_count": len(unique_worlds),
        "worlds": unique_worlds,
        "tasks_count": len(task_ids),
        "job_ids_included": job_ids_used,
        "unmatched_trials_skipped": unmatched_count,
        "mixed_task_checksums": mixed_checksums,
        "incomplete_models": incomplete_models,
        "verifier_error_count": len(verifier_errors),
        "consensus_hold_count": len(consensus_holds),
    }

    summary_payload = {
        "manifest": manifest,
        "models": model_summary,
        "paired_vs_focus": paired_diffs,
        "consensus_holds": consensus_holds,
        "worlds": {w: [r for r in task_rows if world_map.get(r["task_id"], r["task_id"]) == w] for w in unique_worlds},
        "tasks": task_rows,
        "trials": [asdict(t) for t in trials],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    # CSV matrix
    csv_path = out_dir / "summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        header = ["task_id"]
        for a in models:
            header.extend([f"{a}_scored", f"{a}_verdict"])
        w.writerow(header)
        for row in task_rows:
            out_r = [row["task_id"]]
            for a in models:
                c = row["cells"][a]
                inv_str = f" (+{c['invalid']} inv)" if c["invalid"] else ""
                out_r.extend([f"{c['passes']}/{c['scored']}{inv_str}", c["verdict"]])
            w.writerow(out_r)

    # Markdown report
    md = [
        f"# Frontier Calibration & Headroom Report ({out_dir.name})",
        "",
        f"- **Status:** `{manifest['status']}` | **Generated:** {manifest['generated_at']}",
        f"- **Worlds:** {len(unique_worlds)} | **Tasks:** {len(task_ids)} | **Total Trials:** {len(trials)} | **Unmatched Skipped:** {unmatched_count}",
        f"- **Focus Model:** `{focus_model}` ({models.get(focus_model, {}).get('label', focus_model)})",
    ]
    if verifier_errors:
        bad_tasks = sorted({t.task_id for t in verifier_errors})
        md.append(f"- **CRITICAL VERIFIER ERRORS ({len(verifier_errors)}):** tasks `{', '.join(bad_tasks)}` — fix verifier before trusting scores!")
    if mixed_checksums:
        md.append(f"- **WARNING MIXED CHECKSUMS:** `{mixed_checksums}` — do not aggregate across different task versions!")
    if incomplete_models:
        md.append(f"- **INCOMPLETE MODELS (non-zero Harbor exit):** `{', '.join(incomplete_models)}`")

    md += [
        "",
        "## 1. Cross-Lab Leaderboard (Task-Clustered Bootstrap 95% CI)",
        "",
        "| Model | Agent (Effort) | Task-Mean `pass@1` (95% CI) | Unbiased `pass^3` | Scored (+Inv) | Avg Cost ($) | Avg Agent Time |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for alias, s in sorted(
        model_summary.items(),
        key=lambda kv: (kv[1]["task_mean_pass_at_1"] if kv[1]["task_mean_pass_at_1"] is not None else -1.0),
        reverse=True,
    ):
        if s["task_mean_pass_at_1"] is not None and s["bootstrap_ci_95"]:
            ci = f"{s['task_mean_pass_at_1']*100:.1f}% ({s['bootstrap_ci_95'][0]*100:.0f}–{s['bootstrap_ci_95'][1]*100:.0f}%)"
        else:
            ci = "NOT MEASURED"
        p3 = f"{s['pass_pow_3']*100:.1f}%" if s["pass_pow_3"] is not None else "—"
        sc = f"{s['scored_trials']} (+{s['invalid_trials']})"
        cost = f"${s['avg_cost_usd']:.2f} ({s['cost_source']})" if s["avg_cost_usd"] is not None else "—"
        dur = f"{s['avg_agent_sec']:.0f}s" if s["avg_agent_sec"] is not None else "—"
        md.append(f"| **{s['label']}** (`{alias}`) | `{s['agent']}` ({s['effort']}) | {ci} | {p3} | {sc} | {cost} | {dur} |")

    md += [
        "",
        "## 2. Per-Task, Per-Model Results (`passes/scored` + Beta Posterior Verdict)",
        "",
        "| Task | " + " | ".join(models.keys()) + " |",
        "|---|" + "|".join(["---"] * len(models)) + "|",
    ]
    for row in task_rows:
        cells_md = []
        for a in models:
            c = row["cells"][a]
            if c["verdict"] == "NOT MEASURED":
                inv_note = f" (+{c['invalid']} inv)" if c["invalid"] else ""
                cells_md.append(f"NOT MEASURED ({c['passes']}/{c['scored']}{inv_note})")
            else:
                inv_note = f" (+{c['invalid']} inv)" if c["invalid"] else ""
                lo, hi = c["ci_95"]
                cells_md.append(
                    f"{c['passes']}/{c['scored']}{inv_note} [{lo*100:.0f}–{hi*100:.0f}%] · **{c['verdict']}** ({c['posterior_share']*100:.0f}%)"
                )
        md.append(f"| `{row['task_id']}` | " + " | ".join(cells_md) + " |")

    if paired_diffs:
        md += [
            "",
            f"## 3. Paired Task-Bootstrap Comparison vs. `{focus_model}`",
            "",
            "| Peer Model | Shared Tasks | Peer − Focus (95% CI) |",
            "|---|---:|---:|",
        ]
        for d in paired_diffs:
            md.append(
                f"| `{d['peer']}` | {d['shared_tasks']} | {d['peer_minus_focus']*100:+.1f} pp ({d['ci_95'][0]*100:+.1f} to {d['ci_95'][1]*100:+.1f} pp) |"
            )

    if consensus_holds:
        md += [
            "",
            "## 4. Cross-Family Consensus `HOLD` Audit (Rule 7)",
            "",
            "Keys/gates missed by **2+ distinct model families** (re-derive from `environment/` inputs before blaming models):",
            "",
            "| Task | Key / Gate | Families Agreeing Against Key | Models |",
            "|---|---|---|---|",
        ]
        for h in consensus_holds:
            md.append(f"| `{h['task_id']}` | `{h['key']}` | {', '.join(h['families'])} | {', '.join(h['models'])} |")

    report_path = out_dir / "DIAGNOSTIC_REPORT.md"
    report_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    return report_path, has_fatal_issues


def main():
    ap = argparse.ArgumentParser(description="Hardened cross-lab Harbor v1.3+ calibration runner")
    ap.add_argument("--tasks-dir", type=Path, required=True, help="Dataset directory containing Harbor task subfolders")
    ap.add_argument("--include-tasks", nargs="+", default=None, help="Optional subset of task folder names to run")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for Harbor jobs and summary reports")
    ap.add_argument("--models", nargs="+", default=None, help="Subset of model aliases (default: neon carbon openai anthropic muse grok)")
    ap.add_argument("--models-file", type=Path, default=None, help="Optional JSON file overriding model IDs/agents")
    ap.add_argument("--env", default="modal", choices=["docker", "modal", "daytona"], help="Harbor container backend")
    ap.add_argument("--k", type=int, default=1, help="Samples per task per model (default: 1 for pilot; use 4–8 for verdicts)")
    ap.add_argument("--n-concurrent", type=int, default=6, help="Harbor concurrent trials per model job")
    ap.add_argument("--max-parallel-models", type=int, default=8, help="Number of models to run in parallel (default: 8)")
    ap.add_argument("--agent-timeout-multiplier", type=float, default=None, help="Optional Harbor --agent-timeout-multiplier")
    ap.add_argument("--budget-usd", type=float, default=30.0, help="Hard USD spend ceiling across models (default: $30)")
    ap.add_argument("--pass-threshold", type=float, default=1.0, help="Reward threshold counted as pass")
    ap.add_argument("--focus-model", default="neon", help="Target model for paired comparison (e.g. neon, muse, grok)")
    ap.add_argument("--gates-dir", type=Path, default=Path("runs/gates"), help="Directory containing gate.json files")
    ap.add_argument("--skip-gate-check", action="store_true", help="Bypass gate.json requirement (for canary/pilot only)")
    ap.add_argument("--ve", action="append", default=[], help="Verifier env var KEY=VAL (repeatable)")
    ap.add_argument("--all-jobs", action="store_true", help="Aggregate across all job timestamps instead of latest per model")
    ap.add_argument("--dry-run", action="store_true", help="Print Harbor commands without executing")
    ap.add_argument("--report-only", action="store_true", help="Skip execution; aggregate existing runs in --out-dir")
    args = ap.parse_args()

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")

    tasks = find_tasks(args.tasks_dir, args.include_tasks)
    if not tasks:
        raise SystemExit(f"No matching task.toml found under {args.tasks_dir}")
    models = load_models(args.models_file, args.models)
    dataset_dir = args.tasks_dir.parent if (args.tasks_dir / "task.toml").exists() else args.tasks_dir
    include_list = [t.name for t in tasks] if (args.include_tasks or (args.tasks_dir / "task.toml").exists()) else None
    task_ids = [t.name for t in tasks]

    print(
        f"Found {len(tasks)} task(s) | Models: {', '.join(models.keys())} | "
        f"k={args.k} | env={args.env} | budget=${args.budget_usd:.2f}"
    )

    if not args.report_only and not args.dry_run:
        or_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if or_key and any(str(c.get("model", "")).startswith("openrouter/") for c in models.values()):
            try:
                import urllib.request

                req = urllib.request.Request(
                    "https://openrouter.ai/api/v1/credits",
                    headers={"Authorization": f"Bearer {or_key}"},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    cdata = json.loads(resp.read().decode("utf-8")).get("data", {})
                tot_c = float(cdata.get("total_credits", 0.0))
                used_c = float(cdata.get("total_usage", 0.0))
                rem_c = tot_c - used_c
                in_flight = min(len(models), max(1, args.max_parallel_models)) * min(len(tasks) * args.k, max(1, args.n_concurrent))
                print(f"[OPENROUTER] Remaining credits: ${rem_c:.2f} (used ${used_c:.2f} / ${tot_c:.2f}) | peak in-flight: {in_flight}", flush=True)
                if rem_c < 5.00:
                    raise SystemExit(
                        f"ERROR: OpenRouter remaining credits (${rem_c:.2f}) below $5.00 in-flight reservation floor. Top up credits at https://openrouter.ai/settings/credits first."
                    )
                if rem_c < 25.0 and in_flight > 4:
                    print(
                        f"[WARN] Low OpenRouter balance (${rem_c:.2f}) with {in_flight} peak in-flight requests may hit HTTP 402 in_flight_budget_exhausted; consider --max-parallel-models 1 --n-concurrent 1.",
                        file=sys.stderr,
                        flush=True,
                    )
            except SystemExit:
                raise
            except Exception as exc:
                print(f"[WARN] Could not check OpenRouter credits pre-flight: {exc}", file=sys.stderr, flush=True)

    incomplete_models: list[str] = []
    if not args.report_only:
        if not args.skip_gate_check and not args.dry_run:
            gate_errs = check_gate_status(tasks, args.gates_dir)
            if gate_errs:
                msg = "ERROR: Refusing to run paid calibration without passing gate.json:\n  " + "\n  ".join(gate_errs)
                raise SystemExit(msg + "\nRun `python3 -m factory.gate <task>` first (or pass --skip-gate-check).")

        harbor_bin = resolve_harbor_bin()
        if not args.dry_run and harbor_bin is None:
            raise SystemExit("ERROR: `harbor` CLI not found on PATH or ~/.local/bin/harbor.")
        harbor_bin = harbor_bin or "harbor"

        if args.dry_run:
            for alias, cfg in models.items():
                jobs_dir = args.out_dir / alias
                cmd = build_harbor_cmd(
                    harbor_bin, dataset_dir, include_list, cfg, jobs_dir,
                    args.env, args.k, args.n_concurrent, args.agent_timeout_multiplier, args.ve,
                )
                print("[DRY-RUN]", " ".join(cmd))
        else:
            def _run_one_model(alias: str, cfg: dict[str, Any]) -> tuple[str, int, float, float]:
                jobs_dir = args.out_dir / alias
                jobs_dir.mkdir(parents=True, exist_ok=True)
                cmd = build_harbor_cmd(
                    harbor_bin, dataset_dir, include_list, cfg, jobs_dir,
                    args.env, args.k, args.n_concurrent, args.agent_timeout_multiplier, args.ve,
                )
                log_path = jobs_dir / "runner.log"
                t0 = time.monotonic()
                print(f"[LAUNCH] {alias} ({cfg['label']}) -> {len(tasks)} task(s) x k={args.k} (log: {log_path})", flush=True)
                with log_path.open("w", encoding="utf-8") as lf:
                    proc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
                elapsed = time.monotonic() - t0
                so_far, _, _ = collect_trials(args.out_dir, task_ids, {alias: cfg}, args.pass_threshold, args.all_jobs)
                model_cost = sum(t.cost_usd or 0.0 for t in so_far)
                return alias, proc.returncode, model_cost, elapsed

            cumulative_cost = 0.0
            items = list(models.items())
            batch_size = max(1, args.max_parallel_models)
            for start in range(0, len(items), batch_size):
                batch = items[start : start + batch_size]
                if cumulative_cost >= args.budget_usd:
                    for alias, _ in batch:
                        print(f"[BUDGET STOP] Reached ${cumulative_cost:.2f} >= ${args.budget_usd:.2f}; skipping {alias}.", file=sys.stderr)
                        incomplete_models.append(f"{alias}(budget_stop)")
                    continue
                with concurrent.futures.ThreadPoolExecutor(max_workers=len(batch)) as pool:
                    futs = [pool.submit(_run_one_model, alias, cfg) for alias, cfg in batch]
                    for fut in concurrent.futures.as_completed(futs):
                        alias, rc, model_cost, elapsed = fut.result()
                        cumulative_cost += model_cost
                        status = "OK" if rc == 0 else f"EXIT {rc}"
                        if rc != 0:
                            incomplete_models.append(alias)
                        print(
                            f"[DONE] {alias:10s} | {status:8s} | {elapsed:5.0f}s | "
                            f"cost=${model_cost:.2f} | cumulative=${cumulative_cost:.2f} / ${args.budget_usd:.2f}",
                            flush=True,
                        )

    if not args.dry_run:
        world_map = read_world_map(tasks)
        trials, unmatched, job_ids = collect_trials(
            args.out_dir, task_ids, models, args.pass_threshold, args.all_jobs
        )
        report_path, has_fatal = summarize_and_write_reports(
            args.out_dir, task_ids, world_map, models, trials, unmatched, job_ids, args.focus_model, incomplete_models
        )
        print(f"\nWrote calibration report: {report_path}")
        print(f"Wrote CSV matrix:         {args.out_dir / 'summary.csv'}")
        print(f"Wrote JSON ledger:        {args.out_dir / 'summary.json'}")
        if has_fatal:
            print("ERROR: Calibration has verifier errors, mixed checksums, or incomplete models.", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
