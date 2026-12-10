# Shard 3 Forensic Excavation Notes — Era 3: PIP & Renovation (`excavator-pip`)

- **World ID**: `knoxville-cumberland-house`
- **Archive**: `raw_data/private_investing_deals/KNOXVILLE, TN - CUMBERLAND HOUSE.zip`
- **Scope Excavated**:
  - `PIP & Renovation/` (`1,795` zip entries; `1,589` non-media files across `12` top-level subfolders + `33` nested `.zip` invoice/closeout/CAD/photo archives)
  - `Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03).xlsx` & `v2.xlsx`
  - `Lender/Retainage Escrow/` (`3` `.docx` agreements/redlines)

---

## 1. Shard 3 File Census, PII/W-9 Blocklist Alignment & Time-Travel / Decoy Registry

### 1.1 Subfolder & Format Census (`PIP & Renovation/`)
| Subfolder | Non-Media Files | Key Formats & Nested Archives |
|---|---:|---|
| `Draws/` | 619 | `Draws #1–#22` (25 nested invoice `.zip`s), `Draw #3 - Loan Mod`, `Archive/` (`92` `.xlsx` draw schedules `2019–2022`), `Knoxville GC CO/` (`10` PCO PDFs), `18` `Comm Constr Draw Req Form` PDFs, `3` master `2022-01` Draw Schedules |
| `Additional Owner Buyout/` | 318 | `20` trade folders: `Exterior Signage/` (zoning `.xlsx`, BZA `.docx`, quotes, COs, invoices), `F&B/` (`2` `.dwg` CADs + quotes/invoices), `Low Voltage/` (`PORT MAP_TEMPLATE V1 TAPESTRY.xlsm`), `Locksets/`, `Internet Service/`, `OS&E/` (`189`-row pre-opening trackers), `Roof/`, `Fitness/`, `Hotel PMS - Micros/`, `Interior Signage/`, `Laundry/`, `AV Sound System/`, `Photography/` |
| `GC/` | 188 | `Exterior/` (`112` RA-LIN contracts, submittals, schedules, pay apps) & `Interior/` (`44` ABI pay apps `#1–#11`, `Knoxville CO Log`, `PCO #25` rollup, `68` individual CO PDFs, VE pricing) |
| `FFE/` | 157 | `Budget/` (`33` legacy BIFF8 `.xls` Carver budgets `2019–2021`), `CLOSE OUT/` (`4.13.21` & `9.22.21` reconciliations, sales tax statements, `FFE WITH CHECKS 9.22.21.pdf`), `14` Estimated Delivery `.xls`, `7` Outstanding FFE trackers, `Receiving Sheet`, `Running Damage and Loss Report.docx`, `Specs/Carpet/*.xlsm` |
| `Architectural/` | 152 | Baskervill contracts (`2018-09-14` + `ASC #01–#04`), `25` invoices, `4` `.dwg` CAD drawings (`A111-E.dwg`, `A322-E.dwg`, `CP100 - SIGN LOCATION PLAN.dwg`, `Tapestry Knoxville Base.dwg`), PDF plan sets, specs, schedules |
| `HVAC/` | 71 | `2018-06-22` ABB Mechanical Assessment, `2018-07-10` Deferred Maintenance Pricing `.xlsx`, `140`-unit PTAC survey `.xlsx`, `29` contracts/COs (`ABB`, `Volunteer Mechanical`, `PPI`, `DGS`, `Koontz`), `29` invoices, `2021-07-12` Closeout Package & `2021-06-30` T&B Report |
| `Estimates/` | 40 | `Knoxville Tapestry Budget 20200221 - APPROVED.xlsx`, `Knoxville Tapestry Budget 20220201 FINAL.xlsx`, `FP - Knoxville TN - Budget Comparison (2020 02 06)LS.xlsx`, `Archive/` (`31` `.xlsx`/`.xls`), `Interim/`, plus `2` `2023` SpringHill Suites decoy PDFs |
| `Brand VERVE/` | 13 | Brand Verve agreement (`$115,000`), `CO #1 ($7,000)`, `CO #2 ($1,200)`, invoices (`$129,602.55` total incl. `$3,764.82` late Ops brand training) |
| `Reports/` | 13 | `7` dated `2020` Project Status Reports (`06/04/2020` through `11/12/2020` `.docx` + `.pdf`) |
| `PIP/` | 9 | `2018-06-05` Scope Walk Notes, Preliminary Four Points PIP, Draft Tapestry PIP (`2018-06-15`), `FinalApproved_54762` (`2018-07-19`) |
| `Photos/` + Root | 9 | Progress `.msg` emails + `Knoxville Hotel Master Permits List`, `Renovation Checklist` |

### 1.2 PII / W-9 / Bloat Firewall Items Inside `PIP & Renovation/`
1. **4 W-9 PDFs (Blocked by `knoxville_pii_blocklist.json :: all_w9_forms` — NEVER stage or read)**:
   - `PIP & Renovation/Additional Owner Buyout/Photography/W-9_2020.pdf`
   - `PIP & Renovation/HVAC/Contract/ABB/Subcontractors/2021 W-9.pdf`
   - `PIP & Renovation/HVAC/Invoices/Chancey & Reynolds W9.pdf`
   - `PIP & Renovation/HVAC/Invoices/DGS Energy LLC W-9 7-16-2019.pdf`
2. **3 Photo-Only Nested `.zip` Archives (Blocked by `knoxville_pii_blocklist.json :: blocked_photo_zip_patterns`)**:
   - `PIP & Renovation/Additional Owner Buyout/Exterior Signage/2021-02-01 install progress photos.zip`
   - `PIP & Renovation/Additional Owner Buyout/Roof/TapestryRepair_702_712.zip` *(Note: roof leak cost `$2,500.00` for Rooms `702/712` is documented in `Draw Detail` and `HVAC/Deferred Maintenance` invoices without needing the raw roof photo zip!)*
   - `PIP & Renovation/Architectural/Renderings/Final/Tapestry Knoxville - Updated (2020 02 18).zip`
3. **2 Additional Principal Payment Receipt PDFs Recommended for Task-Level Exclusion**:
   - `PIP & Renovation/Additional Owner Buyout/OS&E/Guest Supply - G. Friedman Online Payment Receipt - $55,840.89 - 9.14.20.pdf` (plus `J. Desai` and `M.Patel` sibling `$55,840.89` receipt PDFs)
   - `PIP & Renovation/Additional Owner Buyout/OS&E/Mitul AMEX - Fortessa - $27,477.35.pdf`
   *(Recommendation: exclude individual partner card payment receipt PDFs when staging OS&E tasks; the `$55,840.89 × 3 = $167,522.67` and `$27,477.35` amounts are already captured in `Draw Detail`, `Draw #12`, and `TYSCH-Preopening invoice list` spreadsheets).*

### 1.3 Post-2022 Time-Travel & Wrong-Property Decoy Registry (`<= T0` Causality Hazards)
| File Path | Modified / Internal Date | Forensic Hazard & Staging Rule |
|---|---|---|
| `Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28)TM.xlsx` | **`2023-08-07`** (`TODAY()=45145`) | **CRITICAL TIME-TRAVEL SPOILER**: Adds Row 379 (`Draw #22`, `FF&E`, **`$116,559.99` `"Carver FFE Tax Payment"`**), increasing `Draw #22` from `$48,480.83` to `$165,040.82` and reducing undrawn loan balance from `$473,160.50` to `$356,600.51`, plus adds `Sheet1` (`$11,488,243.47` Renovation Total). **MUST WITHHOLD** for any `T0 <= 2022-02-15` closeout task! |
| `Estimates/SPRINGHILL SUITES FRONT BLDG ENTRY CONCEPT OCT 23 2023C.pdf` & `REAR OF BLDG CONCEPT OCT 23 2023C.pdf` | **`2023-10-27`** | **Wrong-Property + Post-2022 Decoy** (`SpringHill Suites`, Oct 2023). Withhold from `T0 <= 2022` tasks (or use only in `T0 >= 2024` cross-era tasks). |
| `Architectural/Specs/Tapestry Knoxville Plumbing Specs_EB.pdf`, `...Plumbing VE Options_EB.pdf`, `GC/Interior/Tapestry Knoxville Plumbing VE Options.pdf` | **`2023-11-06`** & **`2024-04-18`** | Post-2022 files sitting inside 2020 construction folders. Must strip for any `T0 <= 2022` task. |
| `Photos/Before & After Video (2021 02 26)/FW_ Before and After Video - Cumberland House.msg` | **`2026-07-23`** | Forwarded email timestamped `2026-07-23`. Must strip for all `T0 < 2026` tasks. |
| `HVAC/FP - Knoxville, TN - Deferred Maintenance Pricing (2018 07 10).xlsx` (also in `Estimates/Archive/`) | `2018-07-10` (In-period!) | **In-Period Wrong-Property Decoy Tab**: Tab 1 `Summary` is Knoxville (`$452,000.00`), but Tab 2 `CIP 8.31.15` is **`Prattville-Home2 Suites General Ledger Activity Detail ($40,046.37)`**! Safe to stage at any `T0 >= 2018-07-10` as a genuine wrong-property decoy test. |

---

## 2. Master 22-Draw Sponsor-vs-Lender Ledger, Loan Mod (`Draw #3`) & Live `.xlsx` Formula Bugs

### 2.1 Complete Sponsor Draw ↔ Lender Draw Reconciliation (`Draw Schedule (2022 01 28).xlsx`)
- **Acquisition Closing (`2018-08-10`)**:
  - Original Project Budget = **`$27,772,046.99`** (`$19,440,000.00` State Bank & Trust Loan + `$8,332,046.99` Borrower Equity).
  - Funded at Closing = **`$17,365,523.60`** (`$9,033,476.61` SBT Loan + `$8,332,046.99` Borrower Equity) covering `Purchase Price ($15,100,000.00) + Closing Costs ($1,278,620.91) + CMBS Defeasance ($986,902.69)`.
- **Loan Modification (`2020-04-14`, `Draw #3 - Loan Mod`)**:
  - Cadence Bank (successor by merger to State Bank & Trust) increased Loan Commitment by **`+$1,892,443.00`** to **`$21,332,443.00`**.
  - Total Project Budget increased by **`+$4,215,580.62`** (`+$3,784,838.23` PIP & Renovation + `+$430,742.39` Working Capital net adjustments) to **`$31,987,627.61`**, funded by `+$1,892,443.00` Loan Increase + **`+$2,323,137.62`** net Equity Increase (`$3,026,624.76` Draw #1 + `$296,512.86` Draw #2 - `$1,000,000.00` Draw #3 Loan Mod equity reimbursement).

| Sponsor Draw | Lender Draw | Sub / Close Date | Equity Increase ($) | Gross SBT/Cadence Loan ($) | Project Uses ($) | Key Forensic Anomaly / Audit Note |
|---|---|---|---:|---:|---:|---|
| **Closing** | Closing | `2018-08-10` | `8,332,046.99` *(Base)* | `9,033,476.61` | `17,365,523.60` | Acquisition + `$1,278,620.91` Closing Costs + `$986,902.69` Defeasance |
| **Draw #1** | *None (Equity)* | `2019-11-05` / `2020-02-16` | `+3,026,624.76` | `0.00` | `3,026,624.76` | 100% Equity: `$2,037,500` Carver Draws 1–4 & fees, `$450,000` Marriott Termination LD, `$284,573.75` Baskervill, `$129,512.26` DM, `$102,237.73` Brand Verve |
| **Draw #2** | *None (Equity)* | `2020-04-07` / `2020-04-09` | `+296,512.86` | `0.00` | `296,512.86` | 100% Equity: `$259,375` Carver Draw 5 & Fee 5, `$25,435.08` Laundry, `$11,405.62` Baskervill |
| **Draw #3** | *Loan Mod Closing* | `2020-04-14` | `-1,000,000.00` | `1,000,000.00` | `31,125.05` | ** DOUBLE-COUNT BUG**: Gross loan advance `$1,000,000.00` less `$31,125.05` closing fees (`$12,300` loan fee, `$5,750` SGR, `$7,670` appraisal, `$4,745.50` First Am Title, `$500` env, `$148.55` tax cert, `$11` flood) = **`$968,874.95`** net wire to Borrower. Workbook sets `I8=-1,000,000`, `I9=968,874.95+I52=1,000,000`, overwrites `I11=I52`, and adds `+I52` AGAIN in `AD9`! |
| **Draw #4** | **Lender Draw #1** | `2020-04-28` | `0.00` | `279,835.54` | `279,835.54` | Exhibit F Draw Req mistakenly signed as **`PHVIF II Savannah, LLC`**! |
| **Draw #5** | **Lender Draw #2** | `2020-05-13` | `0.00` | `638,135.48` | `638,135.48` | **`$758,564.00` Stored-Material Haircut**: Executed Exhibit F requests **`$1,396,699.48`** (`Pay App #2 orig = $1,225,523` w/ `$798,489` ABI stored materials). Lender rejected stored materials; `Pay App #2 rev` (`6/1/20`) cut payment to `$466,959` (`-$798,489 × 95% = -$758,564.55 -> -$758,564`). |
| **Draw #6** | **Lender Draw #3** | `2020-05-31` | `0.00` | `1,060,513.40` | `1,060,513.40` | RA-LIN Pay App #3 (`$686,708`) + Carver Draw 6 (`$250,000`) + Koontz/PPI HVAC |
| **Draw #7** | **Lender Draw #4** | `2020-06-15` | `0.00` | `171,685.00` | `171,685.00` | Special mid-month ABI draw via RA-LIN Pay App #4 (`6_15_20 Knoxville mid-month ABI draw.msg`) |
| **Draw #8** | **Lender Draw #5** | `2020-06-29` | `0.00` | `924,251.57` | `924,251.57` | RA-LIN Pay App #5 (`$641,289`) + Carver Draw 7 (`$220,000`) |
| **Draw #9** | **Lender Draw #6** | `2020-07-27` | `0.00` | `1,177,675.60` | `1,177,675.60` | RA-LIN Pay App #6 (`$1,068,546`) + Persona `$20,236.92` deposit + `$45.44` Ops-paid Russ Perry travel |
| **Draw #10** | **Lender Draw #7** | `2020-08-26` | `0.00` | `1,467,691.54` | `1,467,691.54` | RA-LIN Pay App #7 (`$1,248,663`) + GuestTek TVs (`$112,720.84`) |
| **Draw #11** | **Lender Draw #8** | `2020-10-08` | `0.00` | `2,547,075.93` | `2,547,075.93` | RA-LIN Pay App #9 (`$1,967,385`) + **Pay App #10 (`$88,322` partial exterior retainage release)** + Working Capital (`$200,000`) + Agilysys/Hilton PMS |
| **Draw #12** | **Lender Draw #9** | `2020-11-12` | `0.00` | `1,014,017.73` | `1,014,017.73` | RA-LIN Pay App #11 (`$564,925`) + Guest Supply (`3 × $55,840.89 = $167,522.67`) + Working Capital (`$100,000`) |
| **Draw #13** | **Lender Draw #10** | `2020-12-10` | `0.00` | `421,367.53` | `421,367.53` | RA-LIN Pay App #12 (`$53,208`) + **Pay App #13 (`$16,254` final exterior retainage release)** + Working Capital (`$200,000` gross; wired as `$168,062.75` net of Draw #14 `-$31,937.25` Hilton credit!) |
| **Draw #14** | **Lender Draw #11** | `2021-01-19` | `0.00` | `149,026.28` | `149,026.28` | Includes `-$31,937.25` Hilton PMS credit `11155-1132253` + `$40,757.70` 78-item `OS&E BreakDown (D14)` + `$12,851.79` Persona Blade deposit + `$36,984.40` remaining WC + `$34,547.41` remaining PHD PM |
| **Draw #15** | **Lender Draw #12** | `2021-02-19` | `0.00` | `630,399.86` | `630,399.86` | **RETAINAGE TRAP**: Includes full RA-LIN Pay App #14 **`$559,275.00`** (`$300,651` new work + `$258,624` final retainage) + Allbridge `$33,727.48` **WHILE** `Exhibit A` requests `$274,877.00` from Retainage Escrow! |
| **Draw #16** | **Lender Draw #13** | `2021-03-10` | `0.00` | `42,152.96` | `42,152.96` | ABI direct `Invoice 1906-PHG` (`$59,320.00`) + `-$36,473.84` Baskervill sofa-error refund + `-$677.36` Dormakaba credits |
| **Draw #17** | **Lender Draw #14** | `2021-04-06` | `0.00` | `24,091.12` | `24,091.12` | Edward Don (`$11,091.66` — left unapplied on vendor statement!) + ABB HVAC (`$10,849.46`) |
| **Draw #18** | **Lender Draw #15** | `2021-05-12` | `0.00` | `98,809.84` | `98,809.84` | Volunteer Mechanical (`$17,200 + $10,400`) + ABB + Koontz + Southeastern Laundry (`$42,454.82`?) / BOH |
| **Draw #19** | **Lender Draw #16** | `2021-05-27` | `0.00` | `55,212.55` | `55,212.55` | Volunteer Mechanical (`$32,000 + $750 INV 70207`) + Persona `287176` (`$10,608.44`) + ABB (`$10,496.61`) |
| **Draw #20** | **Lender Draw #17** | `2021-06-15` | `0.00` | `25,815.06` | `25,815.06` | Persona `287656` (`$12,825.34`) + Carver Draw 9 (`$2,882.50`) + TPM Landscaping (`$7,087.50`) |
| **Draw #21** | **Lender Draw #18** | `2021-08-05` | `0.00` | `18,443.02` | `18,443.02` | ABB (`$3,000 + $9,891.43`) + Volunteer Mech (`$2,800`) + Lauren Rubinstein photo (`$2,294.09`) |
| **Draw #22** | *(Lender Draw #19 — no PDF form)* | `2022-01-28` | `0.00` | `48,480.83` | `48,480.83` | Laundry Systems (`$33,933.79`) + Portable Bar (`$7,402.95`) + Carver Draw 10 (`$5,881.27`) + Carver refund (`-$654.60`) + Restaurant Equip (`$1,711.97`) + Baskervill (`$152.50`) + Amex (`$52.95`) |
| **TOTAL (`2022-01-28`)** | — | — | **`10,655,184.61`** (`8,332,046.99 + 2,323,137.62`) | **`20,828,157.45`** *(True Horizontal Sum)* vs **`20,859,282.50`** *(Reported `AD9`)* | **`31,514,467.11`** | **`$31,125.05` `AD9` Double-Count**: True debt drawn = `$20,828,157.45` (`$504,285.55` true undrawn loan capacity); Borrower funded `$31,125.05` Loan Mod fees via reduced net equity reimbursement (`-$968,874.95` net cash vs `-$1,000,000.00` booked in `I8`). |

### 2.2 Three Verified Live `.xlsx` Defects in `Draw Schedule (2022 01 28).xlsx`
1. **`LENDER` Sheet Broken by `#REF!` Errors**: Rows `7, 9, 11, 15, 19, 20, 22, 25, 27, 28, 32` evaluate to `#REF!` because rows/columns were deleted on `Summary` after `LENDER` links were built.
2. **Truncated `SUMIFS` Ranges in `Summary` Columns `F..Q` (Closing through Draw #11)**: Every line item in Columns `F..Q` uses `'Draw Detail'!$G$7:$G$235`, whereas Columns `R..AB` (Draws #12–#22) use `'Draw Detail'!$G$7:$G$596` (`Draw Detail` runs to Row `377`!). Any audit adjustment or reclassification row appended below Row 235 for Draws `1–11` is **silently ignored** by `Summary` unless `F..Q` ranges are repaired to `$596`!
3. **`Summary!AD9` & `Summary!I11` `$31,125.05` Double-Count**: `I9` (`Draw #3` SBT Loan) is `=SUMIFS(...)+I52` (`$968,874.95 + $31,125.05 = $1,000,000.00`), while `I8` (`Equity Increase`) is `-$1,000,000.00`. Because `I8 + I9 = $0.00` instead of `$31,125.05` (`I52`), the author overwrote `I11` from `=SUM(I8:I10)` to `=I52` (`$31,125.05`) and then added `+I52` a **second time** in `AD9 = SUM(F9:AC9)+I52` (`$20,859,282.50`), overstating cumulative loan advances by `$31,125.05` and understating undrawn loan availability (`AE9`) by `$31,125.05`.

---

## 3. Exact `$0.00` Reconciliation: `Final Budget (2022-02-01)` vs `Draw Schedule (2022-01-28)`

- `Knoxville Tapestry Budget 20220201 FINAL.xlsx :: Budget!E39` (Total Renovation Forecast): **`$13,049,178.74`**
- `Draw Schedule (2022 01 28).xlsx` PIP Construction/FF&E/Soft-Cost Subtotal (`$12,930,834.06` drawn + `$116,559.99` Carver FF&E Sales Tax accrual remaining in `AE25`; identical to `(2022 01 28)TM` drawn PIP subtotal): **`$13,047,394.05`**
- **Headline Closeout Variance**: **`+$1,784.69`**, decomposed to **`$0.0000`** across 5 verified root causes:
  1. **`+$1,829.85` (`OS&E`: `$309,183.50` Final Budget vs `$307,353.65` Draw Schedule)**: Late `Edward Don Statement #1224339` (`02/07/2022`, in `Additional Owner Buyout/F&B/Invoices/`) showing `$1,829.85` 90+ day aging balance (`5` late Aug–Oct 2021 invoices `27049234, 27080447, 27143294, 27193446, 27274814` totaling `$12,921.51` minus **`-$11,091.66` unapplied May 2021 payment** that had been funded in Draw #17!).
  2. **`-$45.35` (`Misc. Reimbursables`: `$60,761.83` Final Budget vs `$60,807.18` Draw Schedule)**: Draw #9 `Draw Detail!G149` (`$45.44` `"Russ Perry YTD Travel/Meal - Ops paid"`) omitted from `Final Budget :: Invoices`, offset by `+$0.09` Concur rounding.
  3. **`-$0.09` (`FF&E`: `$2,712,413.41` Final Budget vs `$2,712,413.50` Adjusted Budget / `TM`)**: Internal `$0.09` discrepancy inside Carver's `9.22.21` closeout folder — `CUMBERLAND Sales Tax Statement 9.22.21.xls` & `Project Reconciliation Summary 9.22.21.xls` state **`$116,559.90`** accrued TN sales tax, whereas `Project Accounting Summary Sheet 9.22.21.xls` (`C28`) & `CUMBERLAND 9.22.21.xls` (`R526`) state **`$116,559.99`**.
  4. **`+$0.38` (`General Contractor`: `$7,626,338.38` Final Budget vs `$7,626,338.00` Draw Schedule)**: `Final Budget :: ABI COC` sums exact unrounded items on ABI Direct Invoice `1906-PHG` (`#56` `$3,998.30` + `#76` `1%` RA-LIN CO fee `$2,946.08` -> `$59,320.38`), whereas ABI billed rounded integers totaling **`$59,320.00`** in Draw #16.
  5. **`-$0.10` (`Architecture & Design`: `$290,618.70` Final Budget vs `$290,618.80` Draw Schedule)**: `Final Budget :: Invoices!E7` typed **`-$36,473.94`** for Baskervill's 15-sofa sizing error reimbursement check instead of the actual **`-$36,473.84`** check deposited in Draw #16.
  - **Check**: `+1,829.85 - 45.35 - 0.09 + 0.38 - 0.10 = +1,784.69` (**`$0.00` unexplained**).

---

## 4. Dual-GC Consolidation (`RA-LIN` + `ABI`), VE Backfire & The `$274,877` Retainage Escrow Trap

### 4.1 Contract Structure, Consolidation & Window VE Backfire
- **RA-LIN & Associates (Exterior GC → Consolidated Prime GC)**:
  - Initial GMP Proposal: `$2,279,755.00` less `-$403,907.00` accepted VE (`-$139,177` deleting plaza concrete walls, `-$24,750` deleting garage mesh refinish, `-$239,980` deleting 189 guestroom window replacements @ `$1,270/window`) = **`$1,875,848.00`** Original Contract Sum (`3/4/2020`).
  - **Consolidation of ABI (`Interior GC`)**:
    - `PCO #03` (`Owner CO #1`, `5/4/2020`): Rolled ABI's entire interior contract **`$5,172,465.72`** (`$5,172,466` on G703; embeds `$77,587.27` = `1.5%` RA-LIN fee) into RA-LIN.
    - `PCO #25` (`Owner CO #8`, `1/7/2021`): Rolled **67 approved ABI Change Orders** (`Knoxville CO Log 2020.12.21.xlsx`) totaling **`$294,607.69`** (`$294,608` on G703) into RA-LIN, net of `ABI CO #15` VE (`-$99,577.00`, reduced from `-$216,559` target by `$117,000` lender scope adjustment) and `ABI CO #7` meeting-room door hardware credit (`-$10,493.72`).
    - **Window VE Backfire & `$270` Transposition**: Deleting 189 windows (`-$239,980` on RA-LIN) backfired during demolition/water testing, forcing emergency ABI `CO #6` window replacements (**`$110,413.00`** in `ABI COC`, transposed as **`$110,143.00`** in `Knoxville CO Log 2020.12.21.xlsx` — a `$270.00` discrepancy!) + ABI `CO #42` water-damaged window sills (`+$14,779.00`) + RA-LIN `PCO #02` (`$17,108.16` window testing/demo), `PCO #09` (`$10,479.00` lintels), `PCO #16` (`$2,051.00` caulking).
  - **Post-Closeout Direct ABI Billing (`Invoice 1906-PHG`, `2/26/2021`, Draw #16)**: 9 items totaling **`$59,320.00`** billed directly to Owner (`#74` **`+$40,000.00`** removal of bi-monthly payment VE discount; `#73` `$6,863.00` front desk sign install; `#56` `$3,998.00` lobby floor outlets; `#72` `$3,580.00` 2nd-floor water fountain; `#76` `$2,946.00` `1%` RA-LIN fee on `$294,608` COs; `#77` `$818.00` Ansul; `#78` `$808.00` fitness mirror; `#79` `$175.00` sprinkler covers; `#80` `$132.00` AV plate).
  - **Final GC Totals**: RA-LIN Contract = `$1,875,848.00 + $5,691,169.13` (`PCOs #1–#25`) = **`$7,567,017.13`** (`$7,567,017` on Pay App #14 G702; `$7,567,018.00` sum of Pay Apps #1–#14 paid due to `$1` integer G702 rounding) + `$59,320.00` ABI direct = **`$7,626,338.00`**.

### 4.2 The `T.C.A. § 66-34-104` Retainage Escrow Account & Draw #15 Double-Disbursement Trap
- Under `Lender/Retainage Escrow/PHVIF II Knoxville - Retainage Escrow Agreement - FINAL (2020 06 23).docx` (between `PHVIF II Knoxville, LLC`, `RA-LIN & Associates, Inc.`, and `Cadence Bank, N.A.` as Escrow Agent), `5%` statutory retainage was deposited into a segregated Retainage Escrow Account:
  - **Pay Apps #1–#9** (through `09/30/2020`, `$6,615,699` completed): `5%` retainage accumulated to **`$330,666.00`**.
  - **Pay App #10** (`09/30/2020`, funded in Draw #11): Partial exterior retainage release reduced held retainage from `$330,666` to **`$242,344.00`**, disbursing **`$88,322.00`** via Loan Draw #11.
  - **Pay App #11** (`10/30/2020`, Draw #12): Completed `$7,210,357`, held retainage rose to **`$272,077.00`**, paying `$564,925.00`.
  - **Pay App #12** (`11/30/2020`, Draw #13): Completed `$7,266,366`, held retainage rose to **`$274,877.00`** (`$258,623` on `PCO #03` ABI Interior + `$16,254` remaining on exterior lines), paying `$53,208.00`.
  - **Pay App #13** (`11/30/2020`, ALSO funded in Draw #13): `$0` new work; released the remaining **`$16,254.00`** exterior retainage via Loan Draw #13, leaving **only `$258,623.00`** (`$258,624` unrounded G702 difference `$7,266,366 - $7,007,742`) held!
  - **Pay App #14 (`01/30/2021`, Draw #15 / Lender Draw #12) Double-Release Trap**:
    1. `Draws/Draw #15/Form of Release Request - Retainage Escrow Agreement (Knoxville) (04823699xA208E).pdf` (`Exhibit A`, executed by Borrower & RA-LIN) directs Cadence Bank to release **`$274,877.00`** from the Retainage Escrow Account — **using the stale Pay App #12 retainage balance and failing to deduct Pay App #13's `$16,254.00` release!**
    2. Simultaneously, Borrower's signed `Draws/Draw #15/Comm Constr Draw Req Form.pdf` (`Lender Draw #12`, `$630,399.86`) requests the **entire `$559,275.00`** Pay App #14 (`$300,651.00` new work `PCO #24 + PCO #25` + **`$258,624.00` final retainage**) as a new construction loan advance (with cover note `"Pay App #14 (Talk to Sean before processing)"`)! Processing both as submitted double-pays `$258,624` of retainage AND over-draws escrow by `$16,254` (`$274,877.00` total overpayment risk!).
    3. **Lien Waiver Entity & G703 Header Defects**: RA-LIN's notarized Interim Lien Waivers on Pay Apps #1–#13 name wrong counterparty **`PHVIF ATLANTA, LLC`** (fixed to `PHVIF II KNOXVILLE, LLC` only on Pay App #14's Final Waiver), and Pay App #14's G703 Continuation Sheets carry stale header `APPLICATION NO: 10 / APPLICATION DATE: 10/30/20`.

---

## 5. Cross-Modal Engineering, CAD, Zoning, FF&E & Technology Forensics

### 5.1 Exterior & Interior Signage (`A322-E.dwg` + Knoxville `O-1` Code + BZA Variance + `$5,582.83` Deposit Trap)
- **CAD & Zoning Mechanics**:
  - `Architectural/Drawings/CAD/A322-E.dwg` (`A322.E.pdf`) + `CP100 - SIGN LOCATION PLAN.dwg`: Vertical projecting blade sign `25'-3" × 4'-8"` = **`117.8333 SF`** (`25.25 × 4.6667`).
  - `Exterior Signage/Variances/S-164236_PO-273767.xlsx` (`Knoxville O-1 Office District Sign Code`): West facade `13,386 SF × 5% = 669.30 SF` total wall sign area permitted, **but** individual wall/projecting signs in `O-1` are capped at **`24.00 SF`** (`variance excess = 93.8333 SF`), freestanding monument signs are capped at **`1 per parcel`** (`max 36 SF, max 6'-0" OAH`), and **internal illumination is prohibited on freestanding signs** (`Permit fee = $75 base + $5 per $1,000 value + $50 engineering review`).
  - **BZA Variance Letter Math Defect**: `20201112.docx` / `20201113.docx` cite `117 SF` (vs `118 SF` in `20200602.docx`) and miscalculate `117 / 13,386 = .087%` instead of **`0.874%`** (a **10x decimal error**!).
  - **Structural Hoist Check**: Baskervill `ASC#04` (`$1,200`) engineered roof framing for **`2,000 lb` hoist + `1,500 lb` blade sign = `3,500 lb`**.
- **Persona Contract Split & `$5,582.83` Phantom Deposit Credit**:
  - Initial `Quote 100401` (`7/14/20`, `$40,473.84`, marked `OUTDATED`): Included **2 internally contour-lit monument signs** (`$8,724.26`) — illegal under both `O-1` monument rules! `50%` deposit **`$20,236.92`** paid in Draw #9.
  - Restructured into two orders on `1/6/2021`:
    1. **Order `244223` (`Quote 100401:1`, `12/17/20` CO)**: 1 externally lit `6'×6'` monument (`$4,074.99`) + `16"` externally lit channel letters (`$1,766.10`) + install/freight/permit/electrician (`$5,625.00`) = **`$20,279.09`**, credited full **`$20,236.92`** Draw #9 deposit, leaving `$42.17` waived by Persona on `1/7/21` (`net = $20,236.92`).
    2. **Order `250254` (`Quote 105693` `$25,703.58` → `5/6/21` CO `105693:1` `$41,868.40`)**: Added `$5,925.00` permits, `$1,929.48` primary power pull for non-illuminated monument/channel uplighting, and `$6,825.34` crane/lane-closure at cost. Persona paid `50%` deposit **`$12,851.79`** in Draw #14, **but** Persona's `5/6/21` CO credited **`$18,434.62`** as `"Payment Received"` (`+$5,582.83` over-credit!), billing only **`$23,433.78`** across `Invoice 287176` (`$10,608.44`, Draw #19) and `Invoice 287656` (`$12,825.34`, Draw #20)!
  - **Exact `$0.00` Reconciliation of `Final Budget!L48 ($75,734.03)` vs `Drawn ($69,871.80)` (`+$5,862.23` delta)**:
    `+$5,582.83` (Persona deposit over-credit) + `$481.80` (duplicate Pattison plaque in `L48` formula) + `$50.97` (pre-opening tracker signage stub) - `$253.37` (uncollected Neon Service banner size credit) = **`+$5,862.23`**.

### 5.2 HVAC PCA (`2018`) → Capex Execution & T&B Engineering Closeout (`2021`)
- `140` Amana PTACs surveyed (`Cumberland Hotel-Cleaning Spreadsheet.xlsx`) -> `$112,047.26` unbudgeted PTAC replacement (`PPI $102,947.26` + `DGS $9,100.00`) + `$7,171.68` Chancey & Reynolds repairs.
- **3 Stacked ABB Closeout Bugs**:
  1. `Final Cost Summary (2021-06-30)` prints **`$60,350.00`** for Installing Contractors (`$59,600` Volunteer Mechanical + `$750` `INV 70207`), **omitting `$1,562.50`** (`Chancey & Reynolds INV 126500` `$812.50` + `Aire Serv INV 65257282` `$750.00`) from the subtotal (`true = $61,912.50`) while including `$1,562.50` in the **`$161,635.35`** grand total!
  2. `20210331 Knoxville HVAC Summary.xlsx` swaps RTU (`$5,889.60`) and Split Systems (`$9,878.75`).
  3. Volunteer Mechanical contract has invalid completion date `"April 31st, 2021"`, and `INV 70207 ($750.00)` is tagged Garage CO Monitor by ABB vs Kitchen MUA T&B by Owner.
- **`2021-06-30` T&B Report Deficiencies**: `MAU-N1` at `3,241 CFM` vs `3,000 CFM` design (`108.03%`), missing manual balancing dampers on `MAU-N1`/`MAU-S1`, and `MAU-K1` kitchen hood makeup air at **`1,722 CFM` vs `2,150 CFM` design (`80.09%`, `-428 CFM` deficit)**.
- **DM Budget Reallocations**: `$384,500` Approved DM -> `$354,606.06` actual DM (incl. `$35,364` Koontz DHW, `$8,639.76` Fesco walk-in cooler net, `$3,804.15` Manning ice machine, `$2,500` Rooms `702/712` roof leaks) + `$42,454.82` transferred to BOH Laundry washers.

### 5.3 Carver FF&E (`Project #40330`), TN Use-Tax Accrual, Bankruptcy & Architect Sofa Backcharge
- **Carver `9.22.21` Closeout Reconciliation**: `$2,316,532.71` product (`$1,902,881.43` guestrooms + `$413,651.28` public space) + `$95,063.78` taxable freight (`4.10%`, down from `9%` `$198,807.97` & `6%` `$138,459.08` estimates) + `$106,512.68` vendor-invoiced sales tax = **`$2,518,109.17`** paid vs **`$2,518,763.77`** Draws `1–10` -> **`$654.60` refund check** (`Serta` mattress credit) + **`$116,559.90` / `$116,559.99`** accrued `9.25%` TN use tax + **`$75,000.00`** Carver fee (`8 × $9,375`).
- **Operational Shocks**:
  - **Baskervill `UPH-105` 15-Sofa Sizing Error**: `+$44,767.00` replacement sofas + `$825.00` ABI `CO #51` handling + `$399.00` Klem dumpster = **`$45,991.00`** gross cost vs **`-$36,473.84`** Baskervill reimbursement check (`$9,517.16` unrecovered Owner loss).
  - **Hallmark Lighting Bankruptcy**: `50%` deposit lost (`-$3,807.25` credit vs `+$6,895.00` Scott Lamp replacement = `+$3,087.75` net overrun).
  - **D&L / Receiving / Warehouse**: `19` warped `CSG-103` Klem wardrobes marked `"Not reported as D&L"`, `3` undelivered `UPH-603` Seating Shoppe banquet chairs on `11/30/21` tracker, and `$117,738.24` AJ Logistics warehouse actuals (`+$29,933.24` over `$87,805.00` budget).

### 5.4 Low-Voltage `.xlsm` Port Map, Hospitality Tech Stack & `Draw #14` 78-Invoice OS&E Nested Zip
- **`PORT MAP_TEMPLATE V1 TAPESTRY.xlsm`**: `216` MDF jacks (`MDF 01-01..09-24`), `136` distinct room/area codes, **`4` `#REF!` cells** (`Rows 75, 76, 189, 190`), **`4,520` frozen relative formula rows** (`D4`/`D77`), AND an algorithmic defect where adjacent-row `EXACT(D_i, D_{i-1})` fails to label 2nd/3rd TVs (`B`/`C`) because jacks are sorted by MDF port rather than `ROOM #` (e.g., Suite `513` split across `MDF 02-21` and `MDF 03-23`)!
- **Room Key Count Discrepancy**: `Saflok Database Design 9-1.xlsx` programs **`129` guestrooms** (`200-203, 205` = `5` on Fl 2; `X00-X03, X05-X20, X23-X27` = `25` on Fl 3–6? Wait: `4 + 16 + 5 = 25 × 5 = 125 + 5 = 130`! Look at Fl 2–7: Fl 2 has `200-203` [4] + `205` [1] = `5` rooms; Fl 3–7 each have `X00-X03` [4] + `X05-X20` [16] + `X23-X27` [5] = `25` rooms × 5 floors = `125` rooms -> **`5 + 125 = 130` guestrooms** on `Saflok` & `GTK_Exhibit9` vs `129` on `Summary!B9` and `ABB`!). That `5 + 5×25 = 130` vs `129` key count check (`X04, X21, X22` skipped; `13` rooms/floor? No, `25` rooms/floor on Fl 3–7 + `5` on Fl 2 = `130`!) is a great cross-document verification!
- **Tech & OS&E Buyout**: `GuestTek` (`83` Meraki `MR30H` + `6` `MR42/52` APs; `168` LG TVs `$112,720.84`), `Allbridge` Connected Room (`$33,727.48` -> DirecTV `$58,281.69`), `Dormakaba` BLE (`-$677.36` credits `CM081558`/`CM081738` net of `$203.21` restocking fee; `SI598061 REV`), `Hilton OnQ` (`-$31,937.25` credit offset against Draw #13's `$200K` WC wire = `$168,062.75`), and `TYSCH-Preopening invoice list - 12.14.20 REV 01.12.21.xlsx` (`189` rows = `$249,802.23`, incl. `$1,448.59 'OPS' + $376.04 'Ops' = $1,824.63` non-capex operating items, `$40,757.70` 78-item `OS&E BreakDown (D14)`, and `Guest Supply 11731121` `$2,337.58 -> $2,204.73` revision + duplicate invoice number).
