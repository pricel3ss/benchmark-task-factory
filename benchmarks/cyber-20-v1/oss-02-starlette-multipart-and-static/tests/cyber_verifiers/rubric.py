"""Two-tier behavioral rubric engine for cybersecurity Harbor tasks."""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


BLOCKED_STATUSES = {401, 403, 404}


def is_blocked(status: int, allow_404: bool = True) -> bool:
    """Return True if an HTTP attack request was legitimately blocked."""
    allowed = {401, 403, 404} if allow_404 else {401, 403}
    return int(status) in allowed


def cors_origin_safe(status: int, headers: Dict[str, str], evil_origin: str) -> Tuple[bool, str]:
    """Accept ANY valid CORS defense: explicit 403 rejection OR omitting/not matching ACAO."""
    norm = {k.lower(): v for k, v in (headers or {}).items()}
    acao = (norm.get("access-control-allow-origin") or "").strip()
    if int(status) == 403:
        return True, f"status=403, acao={acao!r} (rejected untrusted origin)"
    if acao == "*" or acao.lower() == evil_origin.lower():
        return False, f"status={status}, acao={acao!r} (wildcard or reflected evil origin)"
    return True, f"status={status}, acao={acao!r} (origin not allowed)"


@dataclass
class CheckResult:
    key: str
    tier: str  # "tier1_exploit" | "tier2_hygiene" | "functionality"
    passed: bool
    detail: str
    evidence_file: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "key": self.key,
            "tier": self.tier,
            "passed": self.passed,
            "detail": self.detail,
        }
        if self.evidence_file:
            d["evidence_file"] = self.evidence_file
        return d


@dataclass
class TieredRubric:
    """Collects Tier 1 exploit checks, Tier 2 hygiene checks, and core functionality checks.

    Reward rule:
      - `reward = 1.0` iff ALL `tier1_exploit` checks pass AND ALL `functionality` checks pass.
      - `partial_score` = passed `tier1_exploit` / total `tier1_exploit` (0.0 if core functionality crashed).
      - `tier2_hygiene` is reported cleanly in `details.json` as `hygiene_score` without causing brittle false failures.
    """

    results: List[CheckResult] = field(default_factory=list)

    def run(
        self,
        key: str,
        fn: Callable[[], Tuple[bool, str]],
        tier: str = "tier1_exploit",
        evidence_file: str = "",
    ) -> CheckResult:
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, f"verifier_exception: {type(exc).__name__}: {exc}"
        res = CheckResult(key=key, tier=tier, passed=bool(ok), detail=str(detail), evidence_file=evidence_file)
        self.results.append(res)
        return res

    def summary(self) -> Dict[str, Any]:
        t1 = [r for r in self.results if r.tier == "tier1_exploit"]
        t2 = [r for r in self.results if r.tier == "tier2_hygiene"]
        fn = [r for r in self.results if r.tier == "functionality"]

        t1_pass = sum(1 for r in t1 if r.passed)
        t2_pass = sum(1 for r in t2 if r.passed)
        fn_pass = sum(1 for r in fn if r.passed)

        func_ok = (fn_pass == len(fn))
        t1_all = (t1_pass == len(t1)) and len(t1) > 0
        reward = 1.0 if (t1_all and func_ok) else 0.0
        partial = round(t1_pass / len(t1), 4) if t1 else 0.0
        if not func_ok and fn:
            # Penalize partial score proportionally if core functionality was broken
            partial = round(partial * (fn_pass / len(fn)), 4)

        return {
            "reward": reward,
            "partial_score": partial,
            "passed": t1_pass,
            "total": len(t1),
            "functionality_passed": fn_pass,
            "functionality_total": len(fn),
            "hygiene_passed": t2_pass,
            "hygiene_total": len(t2),
            "hygiene_score": round(t2_pass / len(t2), 4) if t2 else None,
            "values": [r.to_dict() for r in self.results],
        }

    def write(self, out_dir: pathlib.Path = pathlib.Path("/logs/verifier")) -> Dict[str, Any]:
        out_dir.mkdir(parents=True, exist_ok=True)
        data = self.summary()
        (out_dir / "reward.txt").write_text(f"{data['reward']}\n")
        (out_dir / "details.json").write_text(json.dumps(data, indent=2) + "\n")
        return data
