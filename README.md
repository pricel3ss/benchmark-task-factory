# Benchmark & Task Factory

A standalone engineering repository for designing, scaffolding, verifying, auditing, and calibrating **frontier AI benchmarks and RLVR environments** on the **Harbor v1.3+** standard.

Cleanly separated from upstream data-intake/triage workflows so public showcase splits, verifier suites, and buyer-ready Harbor packs can be developed, tested, and shipped with zero confidentiality bleed.

---

## Repository Map

| Path | Purpose |
|---|---|
| `second_brain/` | **Unified Benchmark Second Brain:** 273 structured benchmarks (`MASTER_CATALOG.json`/`.csv`), 26 frontier 2026 deep-dive architecture cards, 6 reusable design-pattern playbooks (`PATTERNS/`), 340 deduplicated Exa sources, plus `exa_crawler.py` & `query_brain.py`. |
| `docs/BENCHMARK_LANDSCAPE_2026.md` | Full late-2026 competitive landscape across 40+ frontier benchmarks, RL gyms, and environment-native startups. |
| `docs/SPEC_STANDARD.md` | Our house Harbor v1.3+ benchmark & task specification (separate verifiers, 3-layer verification, hard severity gating, 3-family judge panels, `pass@1` + `pass^3` + Pareto cost/tokens). |
| `docs/HARDENING_CHECKLIST.md` | Anti-reward-hacking (`H1–H23`), Merif-style 6-probe geometry/state checks, and `Custodes`-style 5-bucket QA audit checklist. |
| `templates/` | Production Harbor v1.3+ starter templates: `harbor_deterministic/` (code, CAD, geometry, DB state) and `harbor_hybrid_rubric/` (deterministic helper + atomic binary rubric + severity gating + SHA-256 tamper guard). |
| `factory/` | CLI tooling: `scaffold.py` (new benchmark/task generator), `verify.py` (static `harbor lint` + TOML/hygiene check), `gate.py` (behavioral Oracle×5 + NOP + probes gate), `calibrate.py` (cross-lab Harbor calibration & diagnostic reports). |
| `benchmarks/` | One clean folder per benchmark you build (e.g., `benchmarks/cad-bench-v1/`). |
| `raw_data/`, `private_splits/`, `runs/` | **Gitignored** local directories for cleared source data, private held-out test splits, and rollout/calibration traces. |

---

## Quickstart

### 1. Query or Expand the Second Brain
```bash
# Search 273 structured benchmarks
python3 second_brain/scripts/query_brain.py --saturation unsaturated --domain finance

# Search 340 raw Exa sources
python3 second_brain/scripts/query_brain.py --exa-raw "Halluminate"

# Discover similar benchmarks live via Exa /contents + /findSimilar
EXA_API_KEY=... python3 second_brain/scripts/query_brain.py --expand-url "https://deepswe.datacurve.ai/"
```

### 2. Scaffold a New Benchmark Task
```bash
# Deterministic task (code, CAD, geometry, DB state)
python3 -m factory.scaffold \
  --benchmark cad-bench-v1 \
  --task-id cad-01-bracket-3d \
  --template deterministic

# Hybrid deterministic + atomic binary rubric task (structural, finance, legal, ops)
python3 -m factory.scaffold \
  --benchmark joist-bench-v1 \
  --task-id joist-01-distributed-loads \
  --template hybrid
```

### 3. Run Static Verification & Behavioral Ship Gate
```bash
# Static checks (harbor lint + parsed TOML + leak/rubric checks)
python3 -m factory.verify benchmarks/joist-bench-v1

# Behavioral gate (Oracle x5 + NOP x1 + optional probes.json -> gate.json)
python3 -m factory.gate benchmarks/joist-bench-v1/joist-01-distributed-loads --env modal
```

### 4. Offline Re-Grading (After Fixing a Verifier or Rubric)
```bash
harbor job regrade runs/<job-dir> --task-path benchmarks/joist-bench-v1/joist-01-distributed-loads --env modal
```
