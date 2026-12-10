#!/usr/bin/env python3
"""Pytest-compatible wrapper invoking deterministic grade.py checks."""
from __future__ import annotations

import json
import os
from pathlib import Path

import grade


def test_brand_exit_vs_assumption_outputs() -> None:
    grade.main()
    log_dir = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
    reward_doc = json.loads((log_dir / "reward.json").read_text(encoding="utf-8"))
    assert reward_doc["reward"] == 1.0, f"Grade check failed: {reward_doc}"
