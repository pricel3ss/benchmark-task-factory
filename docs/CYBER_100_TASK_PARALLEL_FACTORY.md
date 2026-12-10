# Scaling to 100+ Pure-Cyber Benchmark Tasks in Parallel

## Core Principle (From Our Empirical Frontier Calibration)
Our 13 calibration runs on `openai/gpt-6.1-sol` (`reasoning_effort=high`) proved two hard laws:
1. **Never generate 100 thin variations of 1 repo.** Per `.agents/rules/task-spec-gate.md`, public/private splits and headline value are counted **by distinct world/codebase**, not overlapping slices. A buyer paying for 100 cyber tasks wants **diverse real production codebases, diverse vulnerability classes, and real-world scale** (500–5,000+ files), NOT 100 reskins of ZenPatient.
2. **Never grade with brittle regexes.** Every task must use our **Behavioral Exploit-First Verifier Toolkit** (`factory/cyber_verifiers/`: live HTTP/DB exploits + live Python/Node execution + DOM/Playwright XSS probes + effective AWS IAM policy simulation + two-tier rubric).

---

## 1. Sourcing 20–35 Distinct Real-World Codebase "Worlds" (3–5 Orthogonal Tasks per World = 100+ Tasks)
To reach **100 genuinely hard, high-economic-value cyber tasks** without saturating frontier models or duplicating slices:

| World Source | Target Worlds | Tasks / World | Total Tasks | Vulnerability Families |
|---|---|---|---|---|
| **A. Cleared Proprietary / Client Codebases & Breach Datasets** (ZenPatient + additional client apps/breaches) | 3–5 | 4–5 | 15–25 | Multi-tenant IDOR, RBAC privesc, live DFIR+WAF, AI trust boundaries, AWS IAM/VPCE/S3 |
| **B. Real Historical CVE / GHSA Commits on Large Permissive OSS Repos** (pre-patch commit `parent(fix)` with real multi-thousand-file repo intact — e.g., Go/Rust/Python/Node/Java web apps, auth libraries, proxies, Kubernetes controllers, CI runners) | 20–25 | 2–3 | 50–65 | Auth bypass, SSRF, SQLi/NoSQLi, path traversal, deserialization, JWT/OAuth/SAML flaws, race conditions, sandbox escapes |
| **C. Real Multi-Module IaC & Cloud-Native Stacks** (Terraform, Helm/K8s RBAC, GitHub Actions OIDC, Docker/Compose production stacks) | 5–8 | 2–3 | 15–20 | IAM privilege escalation, OIDC trust misconfig, K8s RBAC/pod escape, network policy bypass, CI/CD workflow injection |

> **Why pre-patch real OSS commits (`parent(fix)` -> `fix`) scale cleanly to 100+:**
> 1. Every task has an **indisputable, real-world CVE/GHSA** with real-world economic stakes.
> 2. The full unpruned production repo (1,000–10,000+ files) gives natural **blind-audit scale** without cherry-picking.
> 3. The upstream security advisory + PoC exploit gives a **100% deterministic behavioral exploit test** (PoC succeeds on NOP -> `0.0`, fails after fix -> `1.0`, plus upstream unit tests verify zero regressions!).

---

## 2. Parallelized 4-Stage Factory Pipeline (`run_workflow` + Modal)
Instead of authoring and gating tasks sequentially one-by-one, run a **staged Python orchestration pipeline** (`run_workflow` + `factory/calibrate_oauth.py` on Modal):

```mermaid
flowchart LR
    S1["Stage 1: World & CVE Miner<br/>(Parallel x10 workers)<br/>Fetch pre-patch repos + PoCs"] --> S2["Stage 2: Task Authoring Swarm<br/>(Parallel x5-8 workers)<br/>Dockerfile + Blind Prompt +<br/>Behavioral Verifier + Oracle"]
    S2 --> S3["Stage 3: Automated Ship Gate<br/>(Modal Parallel x10)<br/>NOP=0.0 + Oracle=1.0 (x3) +<br/>Anti-Shortcut Probes"]
    S3 --> S4["Stage 4: Multi-Model Calibration<br/>($0 OAuth: Codex + Claude)<br/>IRT Band Filter (20%-65%) +<br/>Automated Failure Audit"]
```

### Key Engineering Components to Build Once
1. **Shared Base Images (10x Faster Docker/Modal Builds):**
   - Pre-build 4 cached base images (`cyber-base-node24-mongo`, `cyber-base-python311-pg`, `cyber-base-go123`, `cyber-base-k8s-tf`) with `cyber_verifiers` pre-installed so each new task builds in **10–20 seconds** instead of 3–5 minutes!
2. **Parallel Task-Authoring Workflow (`factory/parallel_cyber_factory.py` via `run_workflow`):**
   - Takes a manifest (`worlds_manifest.jsonl`: `{world_id, repo_url, pre_patch_sha, cve_id, exploit_spec, category}`).
   - Fans out across `N` isolated worker agents (`parallel(..., max_workers=6)`), each producing a complete Harbor v1.3 task (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`, `tests/grade.py` using `cyber_verifiers`, `tests/evidence_map.json`).
3. **Parallel Automated Gate Runner (`factory/batch_gate.py`):**
   - Runs `NOP x1` + `Oracle x3` in parallel on Modal (with warmup + retry hygiene) — automatically rejects any task where `NOP > 0.0` or `Oracle < 1.0`.
4. **Parallel `$0` Multi-Family Calibration (`factory/calibrate_oauth.py` batch mode):**
   - Runs gated tasks in parallel across **Codex (`gpt-6.1-sol`, `effort=high`)** AND **Claude Code (`claude-opus/sonnet`, `effort=high`)** at **`$0.00` OpenRouter API spend**, capping concurrency cleanly (`max_concurrent=2-3` per provider to respect subscription rate limits).
   - Auto-flags **20%–65% IN-BAND** tasks and triggers a forensic self-audit worker on every model failure to confirm zero false positives before banking into `exports/`.

---

## 3. Execution Order (Canary-First IRT Gate)
1. **Today (In Progress):** Ship & validate **Tasks 14, 15, 16** on our new Behavioral Exploit-First Verifier (`factory/cyber_verifiers/`) on Modal (`$0` Codex OAuth `effort=high`).
2. **Next (10-Task Pilot Batch):** Build `factory/batch_gate.py` + `worlds_manifest.jsonl` for 10 diverse real-world CVE/GHSA repos across Node, Python, Go, and Terraform/K8s, run the parallel authoring + gating + `$0` calibration workflow, and verify yield & failure quality.
3. **Scale (100+ Tasks):** Once the 10-task pilot hits `>= 70%` gate-pass yield and `>= 40%` frontier-failure yield with zero false positives, expand the manifest to 30+ worlds / 100+ tasks and run overnight in batched parallel waves (15–20 tasks/wave).
