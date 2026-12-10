#!/usr/bin/env python3
"""
Scaffold a new Harbor v1.3+ benchmark task from a hardened house template.

Usage:
  python3 -m factory.scaffold --benchmark cad-bench-v1 --task-id cad-01-bracket --template deterministic
  python3 -m factory.scaffold --benchmark joist-bench-v1 --task-id joist-01-loads --template hybrid
"""
import argparse
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = {
    "deterministic": REPO_ROOT / "templates/harbor_deterministic",
    "hybrid": REPO_ROOT / "templates/harbor_hybrid_rubric",
}

def scaffold_task(benchmark: str, task_id: str, template: str, world_id: str) -> Path:
    src = TEMPLATES[template]
    dst = REPO_ROOT / "benchmarks" / benchmark / task_id
    if dst.exists():
        raise SystemExit(f"ERROR: target task directory already exists: {dst}")

    shutil.copytree(src, dst)

    replacements = {
        "{{BENCHMARK}}": benchmark,
        "{{TASK_ID}}": task_id,
        "{{WORLD_ID}}": world_id or benchmark,
    }
    for path in dst.rglob("*"):
        if path.is_file() and path.suffix in {".toml", ".md", ".py", ".sh", ".json", ""}:
            try:
                text = path.read_text(encoding="utf-8")
                for k, v in replacements.items():
                    text = text.replace(k, v)
                path.write_text(text, encoding="utf-8")
            except UnicodeDecodeError:
                pass
        if path.is_file() and path.suffix == ".sh":
            path.chmod(0o755)

    return dst

def main():
    ap = argparse.ArgumentParser(description="Scaffold a Harbor v1.3+ benchmark task")
    ap.add_argument("--benchmark", required=True, help="Benchmark folder name under benchmarks/")
    ap.add_argument("--task-id", required=True, help="Task directory slug")
    ap.add_argument("--template", choices=sorted(TEMPLATES.keys()), default="deterministic")
    ap.add_argument("--world-id", default="", help="Shared world identifier (for 1-world -> N tasks)")
    args = ap.parse_args()

    out = scaffold_task(args.benchmark, args.task_id, args.template, args.world_id)
    print(f"Scaffolded {args.template} Harbor v1.3 task at: {out}")

if __name__ == "__main__":
    main()
