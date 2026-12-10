# `knoxville-cumberland-v1` — Cumberland House Knoxville Full-Lifecycle PE Real Estate Benchmark (`29` Harbor v1.3 Tasks)

- **World ID:** `knoxville-cumberland-house` (`PHVIF II Knoxville, LLC` — 1109 White Avenue, Knoxville, TN 37916)
- **Source Archive:** `KNOXVILLE, TN - CUMBERLAND HOUSE.zip` (`8.59 GB` compressed / `9.28 GB` uncompressed, `3,033` files spanning `2018–2025`)
- **Task Count:** **`29` Harbor v1.3 tasks** — **`28` mutually value-disjoint step/domain tasks** (`25` `step` + `3` `domain_task`) + **`1` flagship `long_horizon_synthesis` task** (`knox-exit-08`)
- **Local Verification Status:** **`29 / 29` Red-Team GREEN**, **`29 / 29` `stage_guard.py --require-t0` PASS (`0` violations, `0` PII)**, **`29 / 29` `factory.verify --strict-evidence-map` ALL PASSED** (`452` `evidence_map_v1` blocks, `145` shortcut probes `<= 0.10`, `0` Modal / `0` OpenRouter calls spent).

---

## 1. Five-Era Asset Lifecycle Timeline (`2018–2025`)

| Era | Dates | Deal Milestones & Causal Spine | Shards / Tasks |
|---|---|---|---|
| **Era 1 — Acquisition & Initial Underwriting** | Jul–Sep 2018 | `$15.10M` acquisition of the `129`-key Four Points by Sheraton Knoxville (`TYSFP`) from Maximum Hospitality / White Avenue Hotel Partners; `$976.9k` Seller CMBS defeasance + Aug interest; `$8,332,047` Day-1 equity; `$19.44M` State Bank & Trust (`SBT`) senior loan (`$8.88M` funded at close + `$10.41M` PIP holdback); MEP/PCA/zoning DD & vendor contract transition. | `knox-acq-01` .. `knox-acq-06` (`6`) |
| **Era 2 — Franchise Exit & Rebrand** | Mar–Dec 2019 | Hilton Tapestry Collection (`TYSCH`, Facility `#54762`) Franchise Agreement executed (`2019-03-08`); Marriott Franchise Termination & `$950,000` `0%` Promissory Note executed (`2019-10-31`, maturing `2025-08-02`); underwriting model revised (`$11.39M -> $13.43M` renovation budget, `$8.33M -> $10.37M` equity). | `knox-legal-02`, `knox-legal-04` |
| **Era 3 — PIP Renovation & 20-Trade Buyout** | Dec 2019 – Feb 2022 | Dual-GC renovation (`RA-LIN` exterior/prime + `ABI` interior consolidated via `PCO #03`), `22` construction draws (`Sponsor Draw #4 = Lender Draw #1`), TCA `§66-34-104` `5%` retainage escrow, signage CAD/BZA variances, HVAC PCA-to-T&B closeout, Carver legacy `.xls` FF&E closeout & TN use-tax audit, low-voltage `.xlsm` port map, and 189-row pre-opening OS&E audit. | `knox-pip-01` .. `knox-pip-08` (`8`) |
| **Era 4 — COVID Distress, Workouts & Surveillance** | Apr 2020 – Sep 2023 | SBT → Cadence Bank (`+` Atlantic Capital Bank / SouthState) 5-amendment debt state machine (`$19.44M -> $21.33M` Mod #1 upsize -> COVID Deferrals #1/#2 -> `$191.35k` PPP + `$20k` TN Grant -> `2023-01-06` Mod #4 -> `2023-07-27` 5th Amendment `$20.01M @ 6.50%`), DSCR covenant cure surveillance, and Hilton exit-vs-assumption counterfactual. | `knox-legal-01`, `03`, `05`, `06`, `07` |
| **Era 5 — Operations, DST & `$37.0M` Exit** | Sep 2022 – Oct 2025 | Aborted Sept 2022 `$29.0M` sale (`-9.91%` IRR / `0.694x` EM) → 2024 `$42.84M` all-equity DST models (`$33.85M` to Fund II, `$6.30M` sponsor fees) → `2025` T-12 tax accrual normalization (`-$151.6k` credits) → pre-emptive `$37.00M` sale to adjacent parking-lot landlord Shailesh Patel closing `2025-10-02` (`$19.13M` Cadence payoff, `$17.50M` net wire) → NWC double-count restatement, 3-feeder waterfall & cradle-to-grave synthesis. | `knox-exit-01` .. `knox-exit-08` (`8`) |

---

## 2. Complete 29-Task Manifest

> **Totals across `29` tasks:** `2,913` staged environment files (`2,068.92 MiB` combined; max single task `202.96 MiB <= 250 MiB`), `452` `evidence_map_v1` scored blocks, `145` shortcut probes (`5` per task, all `probes/`-prefixed and `<= 0.10`).

| Task ID | Shard | `T0` | Role | Deliverables | Files / MiB | Red-Team | Docker OCR Batch |
|---|---|---|---|---|---:|---|---|
| `knox-acq-01-closing-settlement-defeasance-audit` | Shard 1 (Acq) | `2018-08-10` | `step` | `output/closing_settlement_audit.json` | `53` / `31.97` | GREEN | No (native) |
| `knox-acq-02-cutoff-prorations-trueup-audit` | Shard 1 (Acq) | `2018-08-15` | `step` | `output/proration_trueup_audit.json` | `30` / `9.59` | GREEN | **Yes** (`tesseract`) |
| `knox-acq-03-debt-brand-counterfactual-matrix` | Shard 1 (Acq) | `2018-08-06` | `domain_task` | `output/counterfactual_matrix.json` | `118` / `194.29` | GREEN | No (native) |
| `knox-acq-04-mep-pca-zoning-capex-reconciliation` | Shard 1 (Acq) | `2018-08-07` | `domain_task` | `output/engineering_capex_reconciliation.json` | `37` / `125.16` | GREEN | No (native) |
| `knox-acq-05-xlsm-t12-roll-and-signflip-audit` | Shard 1 (Acq) | `2018-08-06` | `step` | `output/working_model.xlsm`, `output/t12_model_audit.json` | `68` / `32.78` | GREEN | No (native + LO) |
| `knox-acq-06-vendor-contracts-transition-liability` | Shard 1 (Acq) | `2018-07-12` | `domain_task` | `output/contract_assumption_audit.json` | `32` / `55.22` | GREEN | **Yes** (`tesseract`) |
| `knox-legal-01-dscr-covenant-surveillance-cure-2023` | Shard 2 (Legal) | `2023-09-15` | `step` | `output/dscr_surveillance_schedule.xlsx`, `output/covenant_compliance_audit.json` | `100` / `38.94` | GREEN | No (native + LO) |
| `knox-legal-02-rebrand-underwriting-revision-2019` | Shard 2 (Legal) | `2019-12-03` | `step` | `output/knoxville_rebrand_model_2019_12.xlsm`, `output/rebrand_ic_summary.json` | `120` / `191.06` | GREEN | No (native + LO) |
| `knox-legal-03-syndicated-debt-state-machine-2023` | Shard 2 (Legal) | `2023-08-15` | `step` | `output/syndicate_loan_state_ledger.xlsx`, `output/agency_legal_collateral_audit.json` | `112` / `41.17` | GREEN | **Yes** (`tesseract` + LO) |
| `knox-legal-04-marriott-ld-note-milestone-audit-2025` | Shard 2 (Legal) | `2025-08-15` | `step` | `deliverables/marriott_note_payoff_audit.json`, `deliverables/guarantor_liability_memo.md` | `61` / `33.91` | GREEN | No (native) |
| `knox-legal-05-title-survey-easement-compliance-dd` | Shard 2 (Legal) | `2025-06-15` | `step` | `deliverables/seller_legal_diligence_matrix.json`, `deliverables/curative_disclosure_memo.md` | `91` / `50.06` | GREEN | **Yes** (`tesseract`) |
| `knox-legal-06-covid-deferral-relief-reforecast-2020` | Shard 2 (Legal) | `2020-11-10` | `step` | `output/covid_liquidity_bridge_2020_11.xlsx`, `output/covid_workout_audit.json` | `106` / `39.15` | GREEN | **Yes** (`tesseract` + LO) |
| `knox-legal-07-hilton-exit-vs-assumption-counterfactual-2023` | Shard 2 (Legal) | `2023-01-15` | `step` | `deliverables/brand_exit_vs_assumption_analysis.json`, `deliverables/disposition_friction_memo.md` | `58` / `57.35` | GREEN | No (native) |
| `knox-pip-01-retainage-escrow-draw15-gate` | Shard 3 (PIP) | `2021-03-02` | `step` | `output/retainage_escrow_disbursement_gate.json` | `114` / `65.38` | GREEN | No (native) |
| `knox-pip-02-draw-ledger-repair-closeout-recon` | Shard 3 (PIP) | `2022-02-15` | `step` | `output/draw_schedule_repaired.xlsx`, `output/closeout_reconciliation.json` | `36` / `5.51` | GREEN | No (native + LO) |
| `knox-pip-03-dual-gc-ve-co-attribution` | Shard 3 (PIP) | `2021-03-15` | `step` | `deliverables/dual_gc_co_attribution_audit.json` | `111` / `150.54` | GREEN | No (native) |
| `knox-pip-04-signage-cad-zoning-buyout-audit` | Shard 3 (PIP) | `2021-07-15` | `step` | `output/signage_zoning_and_buyout_audit.json` | `85` / `71.16` | GREEN | No (native + CAD) |
| `knox-pip-05-hvac-pca-capex-tb-closeout` | Shard 3 (PIP) | `2021-08-15` | `step` | `deliverables/hvac_pca_to_closeout_audit.json` | `117` / `105.21` | GREEN | No (native) |
| `knox-pip-06-ffe-carver-tax-bankruptcy-sofa-audit` | Shard 3 (PIP) | `2021-12-05` | `step` | `output/ffe_closeout_and_tax_audit.json` | `150` / `26.89` | GREEN | No (native + `.xls`) |
| `knox-pip-07-lowvoltage-portmap-tech-buyout` | Shard 3 (PIP) | `2021-04-15` | `step` | `deliverables/connected_room_port_map_repaired.xlsm`, `deliverables/hotel_tech_stack_audit.json` | `330` / `191.33` | GREEN | No (native + LO) |
| `knox-pip-08-ose-nested-invoices-preopening-audit` | Shard 3 (PIP) | `2021-02-10` | `step` | `output/ose_preopening_reconciliation.json` | `123` (+`27` zip) / `22.07` | GREEN | No (native) |
| `knox-exit-01-dst-syndication-rollforward` | Shard 4 (Exit) | `2024-09-18` | `step` | `output/TAP_Knoxville_DST_Model_2024_09.xlsm`, `output/dst_syndication_memo.json` | `84` / `27.38` | GREEN | No (native + LO) |
| `knox-exit-02-seller-underwriting-normalization` | Shard 4 (Exit) | `2025-08-20` | `step` | `output/buyer_t12_bridge.xlsx`, `output/normalized_underwriting_audit.json` | `61` / `20.77` | GREEN | No (native + LO) |
| `knox-exit-03-inspection-dd-contracts-pip-exposure` | Shard 4 (Exit) | `2025-09-28` | `step` | `output/inspection_exposure_audit.json` | `128` / `91.70` | GREEN | No (native) |
| `knox-exit-04-early-closing-settlement-proration` | Shard 4 (Exit) | `2025-10-01` | `step` | `output/closing_settlement_workpaper.xlsx`, `output/pre_closing_settlement_schedule.json` | `126` / `44.56` | GREEN | **Yes** (`poppler-utils` + `tesseract-ocr`, fail-loud on host) |
| `knox-exit-05-post-closing-nwc-double-count-audit` | Shard 4 (Exit) | `2025-10-23` | `step` | `output/Cumberland_House_Restated_Sales_Analysis.xlsx`, `output/nwc_restatement_audit.json` | `107` / `202.96` | GREEN | No (native + LO) |
| `knox-exit-06-strategic-hold-dst-sale-counterfactual` | Shard 4 (Exit) | `2025-08-14` | `step` | `output/hold_dst_sale_comparison.xlsx`, `output/strategic_alternatives_memo.json` | `145` / `63.00` | GREEN | No (native + LO) |
| `knox-exit-07-spv-entity-waterfall-and-capital-ledger` | Shard 4 (Exit) | `2025-10-23` | `step` | `output/feeder_waterfall_schedule.xlsx`, `output/fund_waterfall_audit.json` | `85` / `19.31` | GREEN | No (native + LO) |
| `knox-exit-08-cradle-to-grave-lifecycle-synthesis` | Shard 4 (Synth) | `2025-10-23` | `long_horizon_synthesis` | `output/knoxville_lifecycle_postmortem.json` | `125` / `60.52` | GREEN | No (native) |

---

## 3. PII, Bloat & Temporal Causality Firewall

All 29 environments are generated reproducibly by `_build/build_knox_*.py` and enforced by [`_build/stage_guard.py`](_build/stage_guard.py) against [`_build/knoxville_pii_blocklist.json`](_build/knoxville_pii_blocklist.json):

- **17 path-level blocklist rules + 3 deep content-scan rules + 93 exact archive paths** strictly exclude: HR rosters/censuses/payroll (`Due Diligence/Human Resources/`, `08. Employee Info/`), partnership Form `1065` & `Personal Tax/` returns, CMBS/SBT personal KYC/PFS/CIP/Beneficial Ownership forms, all `W-9`s & `EIN` letters, driver's licenses (`J Gauntt DL.pdf`), liquor/tax applications carrying SSNs/DOBs, hotel guest-folio/OPERA advance-deposit PDFs, Biloxi `Sale Analysis (2022 09 01).xlsx` (v1 LP/IRA names), `Starr Loss Run*` WC/GL claimant spreadsheets, `Signature Packet (Kevin M. Cadin).pdf`, `General Manager Individual Info Form.pdf`, wire routing sheets, personal credit-card receipts (`Online Payment Receipt`, `Mitul AMEX`, `OS&E Invoices (OSE Tab)/`), and all personal Concur/Amazon/West Elm/AquaVerve/Best Buy draw receipts.
- **Temporal Firewall (`<= T0`):** Enforces both filename date parsing (aware of permit expiration strings) and internal OOXML `docProps/core.xml`, PDF `CreationDate`/`ModDate`/XMP, and nested `.zip` member timestamps.
- **Media Bloat Filter:** Strips `~2.9 GB` of zero-signal `.jpg/.tif/.psd/.mp4/.bmp` dumps so every task environment remains `<= 250 MiB`.

---

## 4. Local Reproduction & Verification Commands

```bash
# 1. Verify all 29 tasks against PII, bloat, size, and <= T0 firewalls
for d in benchmarks/knoxville-cumberland-v1/knox-*; do
  python3 benchmarks/knoxville-cumberland-v1/_build/stage_guard.py "$d" --require-t0
done

# 2. Whole-pack Harbor lint + strict evidence_map_v1 + subset-key collision check
PATH="$HOME/.local/bin:$PATH" .venv/bin/python -B -m factory.verify \
  --strict-evidence-map benchmarks/knoxville-cumberland-v1

# 3. Rebuild any task's staged dataroom reproducibly from raw_data/unpacked/...
python3 benchmarks/knoxville-cumberland-v1/_build/build_knox_<shard>_<nn>.py
```
