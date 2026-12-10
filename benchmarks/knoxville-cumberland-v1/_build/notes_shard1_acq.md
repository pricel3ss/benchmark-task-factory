# Shard 1 Forensic Excavation Notes — Era 1: 2018 Acquisition, 57 `.xlsm` Matrix, 411-File DD, PSA & August 10 Closing

**Author:** `@excavator-acq`  
**World ID:** `knoxville-cumberland-house`  
**Scope:** `Model/` (57 `.xlsm` underwriting workbooks across `M/`, `MA/`, `DM/`), `Committee Memo/`, `Debt Memo/`, `LOI/`, `PSA/`, `Closing/` (+ `Invoices/` & `Prorations/`), `Due Diligence/` (411 non-photo/non-PII files), and `Lender/` (2014 CMBS Assumption/Defeasance & 2018 SBT/ACB Acquisition/PIP Loan).  
**Pitches File:** `benchmarks/knoxville-cumberland-v1/_build/pitches_shard1_acq.json` (7 mutually orthogonal, source-verified tasks passing Invariants 1–5).

---

## 1. PII Firewall Status & `T0` Internal Metadata Warnings for Wave 1 Builders

### A. Zero PII / Tax / HR / CIP Accessed + Two Guest-Folio Exclusions Discovered
- **0 blocked files accessed** (`Human Resources/*`, `1065` & `Personal Tax/*`, `Proposed Borrower Information`, `005`/`006`/`REO` personal forms, `W-9`s, `CIP's & Beneficial Interest Forms/`, `J Gauntt DL.pdf`, SSN-bearing license applications).
- **CRITICAL BUILDER EXCLUSION (Hotel Guest Folio Names):**
  1. `Closing/Prorations/AR & Advance Deposits.pdf` — Scanned OPERA PMS Guest Ledger (`$35,643.96`, printed `09-AUG-2018 04:27 AM`) and Advance Deposit Ledger (`$90,519.66`) contain individual hotel guest names. **DO NOT STAGE in any task's `environment/`.** For `acq-cutoff-prorations-trueup-audit`, freeze `Night Audit Input!C13 = $35,643.96` and `C15 = $90,519.66` as agreed PMS control totals.
  2. `Due Diligence/Financials/FP - Knoxville, TN - Advance Deposits (2018 06 04).pdf` — Also contains guest reservation names; **DO NOT STAGE.**

### B. `T0` Filename vs. Internal Metadata & Zip-Mtime Audit
`stage_guard.py` inspects **both filenames and internal OOXML/PDF metadata timestamps**. Wave 1 builders should note:

| Archive Path | Filename Date | Internal Metadata Date | Zip Entry Mtime | Builder Action |
| :--- | :--- | :--- | :--- | :--- |
| `Committee Memo/Four Points - Knoxville, TN - Committee Memo (2018 08 14).docx` | `2018-08-14` | `dcterms:modified = 2018-09-27` | `2018-09-27` | **WITHHOLD** for any `T0 < 2018-09-27` (fails `stage_guard.py`). |
| `Closing/Invoices/Glankler Brown legal invoice.docx` | *(none)* | `2018-08-10T16:27:00Z` | `2018-08-10` | Safe for `T0 >= 2018-08-10`. |
| `Closing/Invoices/FP - Knoxville, TN - Baker McKenzie - Invoice (2018 08 09).pdf` | `2018-08-09` | `2018-08-09` | `2018-08-10` | Safe for `T0 >= 2018-08-10`. |
| `Due Diligence/Third Parties/CBRE/FP - Knoxville, TN - CBRE Appraisal (2018 08 01).pdf` | `2018-08-01` | `CreationDate = 2018-08-01` | `2019-03-01` | Passes `stage_guard.py` at `T0 >= 2018-08-01`; normalize OS `mtime` on copy. |
| `Due Diligence/Financials/Knoxville TT 0618.xls` | `2018-06` | Footer `7/26/2018 7:52 AM` | `2018-12-27` | Safe at `T0 >= 2018-07-26`; normalize OS `mtime` on copy. |
| `Closing/Prorations/Proration Schedule Template 08 10 18.xls` | `2018-08-10` | Sheet date `43322` (`2018-08-10`) | `2019-03-05` | Safe at `T0 >= 2018-08-10`; normalize OS `mtime` on copy. |
| `Model/MA/Four Points - Knoxville, TN CBRE Model (2018 08 10)Closing.xlsm` | `2018-08-10` | `modified = 2018-08-14T14:15Z` | `2018-08-14` | **WITHHOLD** on all `T0 <= 2018-08-10` tasks (also contains closing answer key). |
| `Model/M/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm` | `2018-09-24` | `2018-09-27` | `2018-09-27` | **WITHHOLD** on all Aug 2018 tasks. |

---

## 2. Deal Entity Identity & PSA Contract State-Machine (`LOI/` -> `PSA/` -> `Closing/`)

- **Asset:** Four Points by Sheraton Knoxville Cumberland House, 1109 White Avenue, Knoxville, TN 37916 (`129` guestrooms, `7` stories incl. subterranean garage, `105,408` GSF, `0.65` acres, built `1968` / gut-rebuilt `2005` / soft-renovated `2015`, STR `#53785`, Marriott MARSHA `TYSFP` -> Hilton Tapestry `TYSCH`).
- **Seller Operating & F&B Entities:** `White Avenue Hotel Partners, LLC` (fee owner, Maximum Hospitality / Dan McEwan & Gary Prosterman) + `C-Twelve Partners, LLC` (`MK's` restaurant/bar lease terminated at closing via `C-12 Lease Termination.PDF`).
- **Purchaser Chain:**
  1. **LOIs (`04-06` `$15.5M`, `04-17` `$14.5M`, `04-20` `$15.2M`):** Negotiated down from `$17.2M` whisper to **`$15,100,000`** (`$117,054/key`).
  2. **Executed PSA (`2018-05-29`):** Seller `White Avenue Hotel Partners, LLC`, Purchaser `PHG Acquisitions, LLC`.
     - **§1.1 Definitions:** `Cut-Off Time = 12:01 A.M.` on Closing Date (so **August 10, 2018 belongs to Purchaser**; August 9 is Seller's last full day, except Closing-Night Room Revenue & Room Taxes split `50/50` under §6.1(e)). `Operating Equipment` requires Seller to convey **minimum `2.5` turns (par)** of linen/terry inside the `$15,100,000` Purchase Price.
     - **§2.1–2.2:** Purchase Price `$15,100,000.00`; Earnest Money Deposit `$250,000.00` with First American Title Insurance Company (`File No. NCS-909593-ATL`, Atlanta).
     - **§4.7 (Original Financing Premise):** Originally required Purchaser to **assume** Seller's 2014 `$10,300,000` CMBS Loan (`Bancorp Bank` -> `CGCMT 2015-GC27`, Master Servicer `Wells Fargo`) and pay the `1%` assumption fee + costs.
     - **§4.12 & `Escrow Holdback Agt.PDF`:** Mandatory **`$375,000.00` Seller Indemnity Escrow Holdback** retained by First American Title from Seller's proceeds for **9 months** (`Outside Claims Date = May 13, 2019`; `125%` reserve for pending noticed claims).
     - **§6.1(i):** Purchaser reimburses Seller **ONLY for unopened cases/containers** of F&B, operating supplies, and retail/gift-shop inventory at Seller's cost.
     - **§6.1(m):** **120-day post-closing final proration true-up** obligation.
  3. **First Amendment to PSA (`2018-06-27`):** Extended Inspection Period expiration to **July 12, 2018 at 7:00 PM EST** (matching the `Contracts Assumption (2018 07 12)Final.xlsx` election notice).
  4. **Second Amendment to PSA (`2018-07-25`):** Deleted CMBS Loan Assumption and replaced it with **Seller CMBS Defeasance** simultaneous with Closing on **August 10, 2018**, obligating **Purchaser to pay all reasonable defeasance fees, third-party/legal costs, and the Treasury securities defeasance premium**.
  5. **Assignment and Assumption of PSA (`2018-07-30`):** Assigned Purchaser's interest from `PHG Acquisitions, LLC` to **`PHVIF II Knoxville, LLC`** *(contains a recital scrivener's typo referring to the Second Amendment as dated "June 27, 2018" instead of July 25, 2018)*.

---

## 3. August 10, 2018 Master Closing Settlement & 51-CUSIP CMBS Defeasance Forensics

### A. 2014 CMBS Note Mechanics vs. AST 51-CUSIP Portfolio (`Final Executed Portfolio.xlsx`)
- **2014 CMBS Note (`01. Promissory Note.pdf`):** Original principal `$10,300,000.00` (dated `Nov 18, 2014`), **`4.54%` fixed, `Actual/360`**, `360-month` amortization, monthly P&I = **`$52,433.67`** due on the **`5th` of each month** (`Payment Date`).
  - **Note §1.1 `Interest Period`:** Runs from the **`5th` day of each calendar month through the `4th` day of the next calendar month** (`Stated Maturity = December 5, 2024`; open prepayment begins `3` Payment Dates prior = `September 5, 2024`).
  - **Actual OPB after Aug 5, 2018 Payment:** **`$9,682,713.97`** (Seller's earlier defeasance/closing estimate used `$9,682,763.06` — overstated by **`$49.09`**, which became the `$49.09` initial cash deposit in `SUMMARY!F3`).
- **Defeasance Portfolio (`Final Executed Portfolio - Four Points Sheraton Final.xlsx`):**
  - `51` Treasury / Agency strips (`CUSIP 9128282C3` through `9128283J7`, `FFCB 3 11/04/24`, `FFCB 2.94 11/07/24`) funding `$12,324,404.35` of scheduled CMBS debt service starting **September 5, 2018 (`$52,433.67`)** through the open prepayment date.
  - **Securities Cost:** `$10,529,964.36` principal + `$72,728.85` accrued interest = **`$10,602,693.21`** (+ `$49.09` cash = `$10,602,742.30`).
  - **Unadjusted Defeasance Premium:** `$10,602,693.21 - $9,682,713.97 = $919,979.24`.

### B. The Morning Closing-Table Crisis (`Closing Statement (08-10)` Draft -> `ProposedRevision.xlsx` -> `Fully Executed`)
1. **`$10,989.93` Defeasance Interest Double-Count:**
   - First American Title's `08-10` morning draft charged Buyer **`$919,979.24`** (`Defeasance Premium`) **AND** **`$26,864.29`** (`Remaining 22 days of Aug Interest (4.54/360)` = `22 * $9,682,763.06 * 0.0454 / 360`).
   - Because the `$10,602,693.21` Treasury portfolio *already* funds the full `$52,433.67` September 5 payment (covering all of August's interest!), charging Buyer `$919,979.24 + $26,864.29` forced Buyer to pay **31 days of August interest PLUS Seller's 9 pre-closing days (`Aug 1–9` = `9 * $9,682,763.06 * 0.0454 / 360 = $10,989.93`)**!
   - **Resolution (`ProposedRevision.xlsx` Row 13 & `Fully Executed Closing Statement`):** Reduced Buyer's `Reimbursement of Defeasance Premium` by `$10,989.93` to **`$908,989.31`**, and parked the freed `$10,989.93` into `Working Capital - FF&E Reserve` (`Operating Account`) so Buyer's already-initiated **`$8,082,047.00`** equity wire and SBT's **`$8,878,816.60`** loan wire did not have to be re-cut!
   - *(Forensic nuance for `variants.json` / dedicated schema field: Under Note §1.1's actual `Aug 5–Sep 4` Interest Period, Seller's unpaid accrual `Aug 5–9` was **5 days** on `$9,682,713.97` = **`$6,105.52`**, whereas Title used a calendar-month `9/22`-day split on stale `$9,682,763.06`.)*
2. **Omitted `$375,000.00` Seller Holdback Escrow:** Added as Seller Charge (`Row 83`) to First American Title per PSA §4.12.
3. **Glankler Brown `$19,696.72` Legal Split & Baker McKenzie `$28,500.00`:** `Glankler Brown legal invoice.docx` split `$2,500.00` to Buyer (Seller counsel defeasance opinion per Am #2) and `$17,196.72` to Seller; Baker & McKenzie (`$28,500.00` franchise legal) added to Buyer disbursements.
4. **Wrong-Property Decoy & Duplicate-Billing Invoices in `Closing/Invoices/`:**
   - **Wrong-Hotel Decoy (`$5,150.99`):** `FP - Knoxville, TN - Eckert Seamans Invoice (2018 08 07).pdf` bills for **`FAIRFIELD INN CHARLOTTESVILLE ABC LICENSE`** (Virginia liquor license for a completely different Peachtree hotel!) — properly excluded from Knoxville settlement.
   - **Confirmed Duplicate Billing (`$179.00`):** `Hospitality Softnet Intelligence Report ($179.00)` was billed on `PHC - Reimbursement Invoice - 8.7.18.pdf` (`$854.63` travel + `$179.00` = **`$1,033.63`**) **AND** again on `PHVIF II - Invoice to PHVIF II Knoxville (2018 08 09)Revised.pdf` (**`$235,329.00`**, which superseded the `08-06` `$225,329.00` invoice by adding `$10,000.00` Waller ABC trust deposit). Both `$1,033.63` and `$235,329.00` were paid at closing — and in `CBRE Model (2018 08 10)Closing.xlsm` (`Closing Stmt!F47 = 179.0`, `F48 = +F47 = 179.0`), analyst Michael Ritz literally duplicated the `$179.00` row to force his closing model to tie to the two wires!
   - **ABB Invoice vs. Settlement Disbursement (`$4,967.40` vs `$5,686.20`):** `ABB - Mechanical Assessment Invoice (2018 08 06).pdf` shows `$4,967.40` fee + `$718.80` travel reimbursables = **`$5,686.20`** paid on `Row 70`.
5. **Syndicated SBT / Atlantic Capital Bank Loan Closing (`Loan Closing Statement 08-10`):**
   - Total Facility = **`$19,440,000.00`**: Note A `State Bank and Trust Company` = **`$14,440,000.00` (`74.279835%`)** + Note B `Atlantic Capital Bank, N.A.` = **`$5,000,000.00` (`25.720165%`)**.
   - Undistributed PIP Loan Proceeds held back = **`$10,406,523.40`** -> Gross Closing Advance = **`$9,033,476.60`** (`$6,709,950.47` SBT + `$2,323,526.13` ACB).
   - Lender Closing Deductions = **`$154,660.00`** (`0.65%` Origination Fee `$126,360.00` + Lender Counsel `$16,500.00` + CBRE Appraisal `$9,000.00` + SBT Appraisal Review `$2,250.00` + ACB Appraisal Review `$500.00` + Future Release `$36.00` + Flood Cert `$14.00`) -> **Net Wire to Title = `$8,878,816.60`**.
   - **Final Balanced Totals:** Buyer Total Charges/Credits = **`$17,357,731.06`** (`$8,082,047.00` Buyer wire + `$8,878,816.60` SBT wire + `$250,000.00` Deposit + `$136,596.40` RE/PP Tax credits + `$10,000.00` Defeasance Deposit credit + `$271.06` Operating Prorations); Seller Net Cash Disbursed = **`$4,824,961.02`**.

---

## 4. Seven Forensic Discrepancies Inside the `$271.06` Hotel Operating Prorations (`Closing/Prorations/`)

`Proration Schedule Template 08 10 18.xls` settled at `Due Purchaser = $123,018.72` vs `Due Seller = $122,747.66` -> **`Net Due Purchaser = $271.06`**. Every line was audited against PSA Art. I & VI and scanned backup:

1. **Personal Property Tax Transposition (`+$91.00`) + Closing Statement Double-Credit (`$4,740.43`):**
   - `Real Estate Tax!H30` computes **`$4,787.66`** (`221/365` days `Jan 1–Aug 9`: City PP `$2,547.99` on `$4,208.22`, County PP `$2,192.44` on `$3,621.00`, City F&B PP `$25.43` on `$42.00`, County F&B PP `$21.80` on `$36.00`).
   - `Prorations!D23` hardcodes **`$4,878.66`** (`+$91.00` digit transposition of `787` -> `878`)!
   - Worse, First American Title *also* credited Buyer `$2,547.99` + `$2,192.44` = **`$4,740.43`** on Lines 20–21 of the Fully Executed Closing Statement (leaving only `$47.23` F&B PP uncredited, so Buyer received `$4,831.43` excess credit; note also `08-10 Closing.xlsm` `Closing Stmt!B87:B88` swapped the City vs County PP labels!).
2. **Scanned KUB Utility Meter-Read Cycles & `12:01 AM` Cut-Off Error (`-$2,849.92` to Due Purchaser):**
   - `Utilities` tab assumes all 3 meters ran `06/13/18–07/12/18` (`30` days) and accrues `29` days (`07/13–08/10`, charging Seller for Aug 10 despite PSA §1.1 `12:01 AM` Cut-Off Time) = **`$20,341.57`**.
   - Scanned `utilities.pdf` shows:
     - **Electric (`$11,030.67`):** `06/13/18–07/12/18` (`30` days, `$367.6890/day`) -> `28` Seller days (`07/13–08/09`) = **`$10,295.29`** (vs `$10,662.98`).
     - **Water/Sewer/Fire (`$7,611.05`, incl. `$0.21` Round-It-Up):** **`06/16/18–07/17/18` (`32` days, `$237.8453/day`)** -> **`23` Seller days (`07/18–08/09`)** = **`$5,470.44`** (vs `$7,357.35`).
     - **Natural Gas (`$2,401.28`):** **`06/16/18–07/17/18` (`32` days, `$75.0400/day`)** -> **`23` Seller days (`07/18–08/09`)** = **`$1,725.92`** (vs `$2,321.24`).
     - **True KUB Accrual:** **`$17,491.65`** (Seller overcharged by **`$2,849.92`**).
3. **PSA §1.1 (`2.5 Par`) & §6.1(i) (`Unopened Only`) Linen Violation (`$54,220.02` Seller Credit) + `$5.01` Hardcoded Plug:**
   - `Linen Storage Inventory.xlsx` (`$54,220.02`) charges Buyer for **all in-room (`D`), storage (`E`), laundry (`G`), and cart (`H`) linens**, even though PSA §1.1 includes `2.5 par` Operating Equipment inside the `$15.1M` price (`9` of `20` items are *short* of `2.5 par`, including Bath Towels `-44`, Hand Towels `-146`, Wash Cloths `-252`, King Duvets `-14.6`, King Blankets `-22`, Queen Blankets `-29`!) and §6.1(i) reimburses **unopened cases only** (`$0.00` eligible). Furthermore, Row 20 (`Queen Pillow Cases`: `1,524 * $1.67 = $2,545.08`) hardcodes `M20 = $2,550.09` (`+$5.01` plug).
4. **`Accrued Inv!I11` Formula Overwrite (`-$476.41` to Due Purchaser):**
   - `Accrued Inv!I11` (`National Elevator Inc.`, `$671.30` for Aug 1–31) has `=+B11` (`$671.30`, 100% of month) instead of `ROUND(H11*G11, 2)` (`9/31` days = **`$194.89`**). True `Accrued Inv` = `$67.80` (Waste Mgmt) + `$194.89` = **`$262.69`** (vs `$739.10`).
5. **`Beverage Inventory.xls` (`$7,887.84`) Open Bar Pours & Broken Formulas:**
   - Includes open `Bar` bottles (`Column E`) and fractional open-bottle overrides (`F55=0.60` Cruzan Rum ignoring `4` storeroom bottles; `F65=1.30` 1800 Reposado; `F69=1.20` Southern Comfort; `D108=0.70` Campari), while Row 125 (`Amberbock`: `18` storeroom + `20` bar @ `$1.20`) has broken formula `F125 = D1239` (`$0.00`), and Mixers rows 184 (`Mag. Mix`) & 187 (`ginger Beer`) hardcode `Extended = $0.00`.
6. **`Food Inventory.xlsx` (`$5,628.48`) Omitted Tabs, Open Jars & Hardcoded Row 309:**
   - `Prorations!F30` pulls only `Sheet1!J317 = $5,628.48` (where Row 309 `Grain Mustard Djjion` hardcodes `J309 = $16.89` on `0` cases), ignoring `Dry Stock` (which contains open fractional jars + `#DIV/0!` errors on rows 91, 114, 118–120) and `Spices` (all fractional open containers).
7. **Scanned `Prepaids.pdf` (`$14,603.76` Seller Credit) Expired & Non-Assumed Invoices:**
   - `Prepaids!I21` (`In10sity Finance`, `$55.00`) entered `09/01/18–09/30/18` (`100% = $55.00`), whereas `Prepaids.pdf` p. 14 (`Invoice #18846`, dated `7/1/2018`) covered **July 2018 (`07/01/18–07/31/18`)** — 100% expired before closing (`$0.00` credit).
   - `Prepaids!A22` (`Knoxville Area Chamber`, `$497.00`, p. 15) entered `10/21/17–10/20/18` (`$98.04`), whereas the invoice states `2/1/2018 through 1/31/2019` (and Chamber membership was not an assumed contract).
   - `Prepaids!B11` (`Cardiac Science`, p. 1) entered `$500.00` pre-tax (omitting `$46.25` tax handwritten as `$546.25`) with start date `11/29/17` (`43068`) vs `12/01/17` (`43070`) on Row 10 from the same invoice.

---

## 5. `.xlsm` Underwriting Matrix (`57` Workbooks) & Three Major Model Bugs

### A. Evolution Across the 57 `.xlsm` Workbooks
- **LibreOffice `26.8.3.1` Compatibility:** `knox-infra` confirmed all 2018 Peachtree/CBRE `.xlsm` models achieve **100.00% formula parity** via `make_working_copy_knoxville.py` (`patches_knoxville_models.json`: negative-width `OFFSET` fix in `New Gentry Mills!P10`, `YEAR` zero-serial guard in `Print Tables!AX107`, and `EOMONTH("6/1/2018",0)` fix in `09-24 Closingv2` / `2019-07-31 Mitul`).
- **Branch Families:**
  1. **April–May 2018 Brand × Debt Exploration (`MA/`):** Tested `Assume CMBS (4.54%/4.59%, 30-yr amort, 0 IO, ~$9.68M debt)` vs `Defease CMBS` across `Keep Four Points (FPS)`, `Fairfield Inn & Suites (FFIS)`, `Hotel Indigo`, `Marriott Tribute`, and `Hilton Tapestry (TAP)` (`KB`, `MR`, `MP` analyst variants).
  2. **May 17–22 Debt Memo (`DM/`):** `$15.1M` PP + `$11.55M` Reno (incl. `$972,749` Defeasance, `$1,700,859` Marriott LD, `$550,000` DM) = `$27,772,047` Total Cost, `$19,440,433` 70% LTC debt.
  3. **June 20–28 Peachtree vs. CBRE Market Shift (`MA/`):** After Marriott LD negotiations dropped estimated LDs from `$1,700,859` to `$965,000` and CBRE's `06-27` draft letter supported Year-3 Tapestry ADR of **`$176.00`** (`69.66%` Occ -> `$122.60` RevPAR, `$2,567,156` Yr-3 NOI vs Peachtree's conservative `$155.25` / `$169.33`), `CBRE Model (2018 06 25) Tapestry.xlsm` jumped to `13.30%` Unlev IRR / `25.11%` Lev IRR (`@ 6.00%` debt).
  4. **August 5–10 Closing Series & September 24 True-Up (`MA/` & `M/`):** Rolled historicals to `June 2018 T-12`, applied SBT `07-18` Executed Commitment (`5.00%` fixed, `24-mo` IO, `25-yr` amort, `0.65%` orig fee), and wired `Closing Stmt` into `Assumptions!D10:D17`.

### B. Three Real Deal-Team `.xlsm` Bugs Discovered
1. **THE `-$14,041` TELEPHONE EXPENSE SIGN-FLIP BUG (`+$28,566` T-12 NOI OVERSTATEMENT):**
   - `Knoxville TT 0618.xls` reports `Telephone Revenue = $485` and `Telephone Profit = -$14,041` -> true `Telephone Expense = $485 - (-$14,041) = +$14,526`, `House Profit (GOP) = $1,844,655`.
   - Every model from `08-05` through `09-24 Closingv2` (and the `08-14` / `10-11` IC Memos!) entered `CF Analysis - Input!S24 = +485` AND `S34 (Other Expenses) = -14041.00`, turning a `$14,526` expense into a `$14,041` expense credit!
   - **Impact:** Understates T-12 Departmental Expenses (`$1,066,273` vs `$1,094,839`) and **overstates June 2018 T-12 GOP (`$1,873,221` vs `$1,844,655`) and T-12 Adjusted NOI (`$1,116,934.72` vs `$1,088,368.72`) by `+$28,566.00` (`7.40%` reported T-12 Cap Rate vs `7.21%` actual)**!
2. **THE `$1,059,687.31` `65% AS-STABILIZED LTV` VIOLATION IN `CBRE Model (2018 08 10)FourPoints.xlsm`:**
   - `08-10 FourPoints.xlsm` sizes SBT debt on Keep Four Points at `70% LTC` of `$19,133,481.88` = **`$13,393,437.31`**.
   - However, SBT's `07-18` Executed Commitment caps the loan at `min($19,440,000, 70% LTC, 65% As-Stabilized LTV)`. Under CBRE's `08-01` Appraisal, Keep Four Points As-Stabilized Value is **`$18,975,000`**, so **`65% LTV = $12,333,750.00`** — binding `$1,059,687.31` below `70% LTC`! (On Tapestry, `65% × $30,300,000 = $19,695,000 > $19,440,000`, so `70% LTC / $19.44M` binds.)
3. **THE `71.28% LTC` CLOSING-MODEL BUDGET GAP (`08-10 Closing` vs `09-24 Closingv2`) & `$550K` vs `$452K` DM:**
   - `08-10 Closing.xlsm` had `Total Cost = $27,274,200.56` with `$19,440,000` SBT debt (`Scenarios!E24 = 71.28% LTC`, violating `70.00% LTC`) and forgot to update `Renovation & AP!C13` (`$550,000` DM instead of SBT's `$452,000` schedule in `08-07 Budget Sensitivity.xlsm`). On `09-24 Closingv2.xlsm`, Peachtree trued up `Renovation Expense` to `$11,393,426.09` so `Total Project Cost` equaled **`$27,772,047.00`** (`$19,440,000` debt + `$8,332,047` equity = `70.00% LTC`).

---

## 6. Third-Party Technical, Tax & Contract Traps Summary

- **Two Misleading Tax PDF Filenames:**
  1. `Due Diligence/Third Parties/POER/2018-2022 Four Point RE Tax Forecast - UPDATED.pdf` (`05-07-2018`): Named "Four Point RE Tax Forecast - UPDATED" but is actually the **`$8.7M`-CapEx Tapestry Conversion** schedule (`$217,771 -> $252,171 -> $333,890 -> $337,229 -> $347,629`), whereas true Keep Four Points (`05-03-2018`) is `$217,771 -> $219,949 -> $219,949 -> $222,149 -> $251,177`.
  2. `Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - County RE Tax (2017).pdf`: Named `County RE Tax`, but is actually Knox County's **Tangible Personal Property Tax bill (`$3,621.00` on `$569,339` appraised / `$170,802` 30% assessed @ `2.12%`)**. True 2017 County RE Tax on `$11,877,200` real property (`$4,750,880` 40% assessed @ `2.12%`) = **`$100,718.66`** (+ City RE Tax `$117,052.18` @ `$2.4638` = **`$217,770.84`**).
- **Two Wrong-Property Decoy Tabs Inside `Knoxville Deferred Maintenance.xlsx`:**
  - `Summary` = `$402,000` (Knoxville); `Project Cost` = **`$70,062,555.71` (`Springhill Suites & Tapestry Atlantic Station`, 272 keys)**; `CIP 8.31.15` = **`Prattville-Home2 Suites` GL `#10011599999.000`**!
- **Four Consultant Contradictions (`ABB` vs `Terracon PCA` vs `Partner Zoning`):**
  1. **R22 Split Systems & RTU1/WH4:** ABB inventoried `16` R22 split systems = **`64.0` tons (`$162,000`)**, tested `RTU1` operational (`$30,000` 3–5 yr), and found Kitchen `WH4` (tagged `WH3`) out of service; Terracon budgeted `52.0` tons (`$72,800`) and called `RTU1` inoperable (`$5,000` Immediate Repair).
  2. **Fire Pump:** Terracon PCA (echoing `Simplex 2` p. 1 line 198) reports an **electric** fire pump; ABB inspected a **Patterson diesel** fire pump.
  3. **Building Size:** Terracon PCA states `4-story, 80,872 SF`; ABB/CBRE/Insurance establish `7-story, 105,408 GSF`.
  4. **Parking Deficiency & Casualty Cliff:** Partner Zoning (`08-07 FINAL`) surveys `82` spaces (`24` first floor + `58` underground) vs `79` in PCA, against `132` required under the `9/29/2005` Certificate of Occupancy (`132` rooms) = **`50-space` legal nonconforming deficit** (lost upon `>50%` casualty destruction under KZO Art. VI.F).
- **Vendor Contract Assumption & QoE Traps:**
  - `Contracts Assumption` (`06-18 -> 07-10 -> 07-12 Final`) lists `16` vendors (`11` Assumed / `5` Rejected after `Ambius` flipped `N -> Y` on `07-12`), **omitting 4 active contracts** in the folder (`Avendra` 80% purchase mandate / 60d notice; `Safety NetAccess` `$296.56/mo` handwritten 1-yr term / 90d notice; `SimplexGrinnell` `$7,430/yr`; `Waste Management`), while rejecting `Printworks` (`$473.00/mo` 36-mo **noncancelable** copier finance lease `06/2017–05/2020`, leaving `22` months = `$10,406` base obligation with Seller).
  - `capex historical.pdf`: GL `#1650` FF&E (`1/1/2015–4/30/2018`) net additions = **`$425,950.88`** (`$429,710.48` debits minus **`$3,759.60`** Watkins Uiberall CPA AJE credits expensing paint `$729.35`, PIP travel `$1,466.03`, and under-limit FA `$1,564.22`), contrasting sharply with Seller's P&L below-NOI `Other Capital Expenses` (`$930,321` / `$914,228` / `$943,341` / `$879,918`).
  - `STR June 2018.xls` (`#53785`): Seller reported `$0` F&B and `$0` Other Revenue to STR in June 2018, corrupting STR's T-12 `TrevPOR` vs actual P&L `$4,520,291 / 32,670 occ rooms = $138.36 POR`.
