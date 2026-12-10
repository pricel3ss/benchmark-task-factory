# `cyber-octave-v1` — Audit Notes & Hygiene Ledger

> **Created:** 2026-12-06 | **World:** `octave-breach` (1 slice: `octave-01-rce-haystack-triage`)
> **Clearance Status:** Confirmed by Paul (2026-12-06) that Load Data has clearance to evaluate and run frontier models on Octave.

---

## 1. Critical Base64 Scrubbing Catch (Applied to Staged Evidence)

Octave's upstream scrubber masked plaintext credentials in CloudWatch logs, but **did not decode base64-encoded attacker payloads** inside `2026-02-events.ndjson.gz`. Before staging into `environment/evidence/cloudwatch/`, we decoded, scrubbed, and re-encoded every base64 payload:
- Replaced the pre-rotation MongoDB Atlas URI password & cluster hostname with `mongodb+srv://admin:REDACTED_DB_PASS@cluster-sim.mongodb.example/appdb`.
- Replaced real S3 bucket (`healthspanmedia`), DB name (`zenpatient`), and app name (`healthspan-insights`) with `media-bucket-sim`, `appdb`, and `insights-web-app`.
- Replaced all 5 real patient `id_images/` MongoDB ObjectIDs with synthetic hex IDs (`aa0000000000000000000001`–`05`).
- Verified **0 sensitive residue hits** in both plaintext and decoded base64 across all **909,672** staged CloudWatch events (7.26 MB compressed).

---

## 2. Why `octave-01-rce-haystack-triage` Is Frontier-Grade (Unlike `ENG-14780`)

- **True 909,672-event haystack** across 4 monthly gzipped NDJSON files (`2025-11`–`2026-02`) — cannot fit in context; requires real forensic scripting.
- **Multiple real opportunistic threat waves mixed with the actual breach:**
  - `2025-12-04T18:35:07Z`: Earliest RSC deserialization probe (`TypeError: Cannot read properties of undefined (reading 'a')`).
  - `2025-12-05T17:08:57Z`: Earliest shell execution attempt (`powershell -c "288*288"`).
  - `2025-12-06T03:32:34Z`: Botnet drop (`gfxnick.emerald.usbx.me/bot`).
  - `2025-12-07T08:52:09Z`: Earliest `OPENAI_API_KEY` env leak (`/proc/self/environ`).
  - `2025-12-08T10:07:22Z`: Earliest `MONGODB_URI` leak (`ecs/insights-service/5ac37a3adb1140268cf1e4fa3e0b649e`).
  - `2025-12-12T09:45:39Z` / `2026-02-01T02:34:46Z`: Cryptominer wave (`xmrig`).
  - `2026-02-11T23:06Z`–`23:59Z`: Base64-encoded MongoDB dump scripts (`5` `/tmp/*.mjs` scripts targeting `intakes`, `messages`, `orders`, `prescriptions`), `5` `spawnSync /bin/sh ENOBUFS` buffer overflows, and a failed 5-object S3 pivot (`no aws creds file`, `no aws-sdk`, `no container creds`).
- **Anti-shortcut gating:** Reading `package.json` + guessing `s3_pivot_succeeded: false` scores `0.000`.
- **Per-value reporting:** `tests/grade.py` emits a per-value `values` array in `/logs/verifier/report.json`.

---

## 3. Verification & Modal Gate Results

- **`factory.verify --strict-evidence-map` + `harbor lint`:** **PASS** (0 errors, 0 warnings)
- **Modal Gate Ledger:** `runs/gates/octave-01-rce-haystack-triage/gate.json`
  - **Oracle (`solve.sh`, 100% computing oracle):** **5/5 = `1.000`** (0 exceptions)
  - **NOP:** **1/1 = `0.000`** (0 exceptions)
  - **`shortcut_empty`:** **`0.000`** (`<= 0.10`)
  - **`shortcut_pkg_and_false`:** **`0.000`** (`<= 0.10`)
  - **LLM API Spend:** **\$0.00**
