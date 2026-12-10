# `cyber-ir-v1` — Audit Notes, Review Fixes & Supplier Follow-Ups

> **Updated:** 2026-12-06 | **World Count:** `1` (`world_id = "eng-14780"`, 3 slices: `ir-01-forensic-reconstruction`, `ir-02-cleanup-check`, `ir-03-account-audit`)
> **Responds to:** `docs/REVIEW_CYBER_IR_V1.md`

---

## 1. Rights & Hygiene Status (P0 #1 Resolved)

- **Rights status:** Confirmed by Paul (2026-12-06) that Load Data holds legal rights to use the `ENG-14780` package (including the user ID).
- **Hygiene scrub applied anyway:** Replaced the real production user ID with synthetic UUID `a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61` everywhere under `benchmarks/cyber-ir-v1/` (zero residue hits in code, logs, graders, evidence maps, or pycache).
- **Scrub damage repaired (and logged):** Fixed space-in-identifier artifacts (`github.com/copperfield services/voltron` → `github.com/copperfield-services/api`, `RoleRedwood AtlanticAdvisor` → `RoleRedwoodAtlanticAdvisor`, `api.redwood atlantic.com` → `api.redwoodatlantic.com`) across staged evidence. Removed supplier codename and release number from `instruction.md`.
- **Composite traffic decision:** Real-only (no synthetic benign traffic mixed into real logs).

---

## 2. All Review Findings (`docs/REVIEW_CYBER_IR_V1.md`) Addressed

| Finding | Fix Shipped |
|---|---|
| **P0 #1 (Real UUID + residue)** | Synthetic UUID `a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61` everywhere; identifier/hostname spaces repaired; `grep` confirms 0 hits under `benchmarks/cyber-ir-v1/`. |
| **P0 #2 (Pre-filtered single-file stats)** | Dropped all single-file / pre-filtered values (`primary_ip`, `return_ip`, window bounds, status/curl counts, `origin_patch_files`, CloudTrail row counts). Task description honestly states "curated evidence bundle." |
| **P0 #3 (`0.50` file-stats shortcut)** | Added `probes/file_stats.sh` to `ir-01` (and domain-specific naive probes `trust_remediation.sh` to `ir-02` and `flag_all_malicious.sh` to `ir-03`). Code-only and flag-only credit is gated on multi-source join mastery so all shortcut probes score `0.000 <= 0.10`. |
| **P0 #4 (Answer sheet told the story)** | Rewrote `ir-01/instruction.md` with open lists (`privilege_events`, `unauthorized_mutations`, `code_causes`, `evidence_flags`) and `null`/empty placeholders — zero pre-named events and zero printed key values. |
| **P1 #5 (3 one-word booleans + stem collision + CloudTrail timing)** | Replaced the 3 booleans with capped (`<= 8`) location+category `evidence_flags` (`unrecognized_role`, `missing_request_body`, `unproven_account_link`, `unattributed_cloud_activity`). Documented the fake `ashmontsolutions.com` stem collision, third `deal-contact` fix path, and `RoleInternal` assumption in `tests/evidence_map.json`. |
| **P1 #6 (Form penalties + per-value reporting)** | All 3 graders emit per-value rows (`values: [{key, submitted, expected, pass}]`) in `/logs/verifier/report.json`. Accepted receiver/package-qualified identifiers (`UserClaims.HasRole`, `model.RoleInternal`), separated list-length cap checks, and implemented exact start+latency interval joins in `solve.sh`. |
| **Stronger slices built on disk** | Added `ir-02-cleanup-check` (detecting the lingering unarchived business ownership row in the 2026-11-28 DB export) and `ir-03-account-audit` (triaging all 4 external staff-role accounts including the 2 restored older lookalikes under neutral IDs/emails). |

---

## 3. Merged Supplier Follow-Up Asks (`ENG-14780`)

1. **Heads-up on live production cleanup gap:** Your 2026-11-28 `business-owner-rows.jsonl` export still shows the third account (`[third-account]`, added by the attacker's 11:48:23Z claim call) as an active, unarchived owner (`archived_at: null`) of `[business-A]`, and it was never mentioned in the 2026-10-20 remediation record. Worth verifying and revoking in production!
2. **Written permitted-use & remediation confirmation:** Written permitted-use terms for lab evaluation/commercial use, plus confirmation that the incident (including the business ownership row above) is fully remediated.
3. **Clean re-issue of the scrubbed package:** Synthetic user ID (removing the `e82feb23-...` ID from app logs), non-colliding domain pseudonyms (avoiding `ashmontsolutions.com` vs. `ashmontpartners.net`), no spaces inside Go identifiers/imports/hostnames, and browser User-Agent versions left intact.
4. **Compilable minimal Go build (`v5.228.0`) + control PRs:** `go.mod`, `go.sum`, and minimal imported packages (`internal/postgres` types) so `go test` runs cleanly in a sealed container (unlocking `ir-04-working-patch`), plus 10–20 unrelated merged authorization PRs with tests to serve as controls for code-review tasks.
5. **Supporting audit rows & additional incidents:** Staff-tool (`handoff`) audit rows for the two older staff-role accounts, the `[business-B]` valuation recalculation rows, and 5–20 additional historical security/access-control incidents in the same format.

---

## 4. Other Datasets in `raw_data/cyber_security_data/` (Unchanged Status)

- **`Octave — Data Breach` (35.9 MB):** Hold pending rights/de-ID clearance, re-scrubbing over-redacted words/numbers in `FINDINGS.txt`/raw JSONs, deployed commit SHA + schema-only `.env.example`, and `output-3month.log` (812 MB on Drive).
- **`Juicy Orange`:** Hold (56.2/100 — zero logs, zero full repos). Only chase `INV-06` (Host-header/S3 takeover), `INV-01` (SQLi), and `INV-02` (full-table scan OOM) with retained logs + real before/after diffs.
