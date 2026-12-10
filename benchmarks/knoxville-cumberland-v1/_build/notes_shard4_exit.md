# Shard 4 Forensic Excavation Dossier — Era 5 (2022–2025 Operations, 2024 DST Syndication, Buyer DD, Oct 2, 2025 Exit Closing & Full-Cycle 2018–2025 Waterfall)

- **Author**: `excavator-exit`
- **Archive Scope**: `Asset Sale/` (`206` files) + `Entity, Operating Agreement and Org Chart/` (`10` files) + Cross-Era Verification Anchors (`Closing/`, `Lender/`, `Franchise/`)
- **Companion Pitch Spec**: `benchmarks/knoxville-cumberland-v1/_build/pitches_shard4_exit.json` (`8` pitches: `7` mutually-disjoint `"step"` tasks + `1` `"long_horizon_synthesis"` flagship)

---

## 1. Critical Firewall, PII, Timestamp & Tooling Alerts for `knox-infra` and Task Builders

### 1.1 Content-Level PII / Sensitive Files Caught in Shard 4 (MUST ADD TO `knoxville_pii_blocklist.json`)
Beyond the 4 obvious filename-matched PII files already in `knoxville_pii_blocklist.json` (`08. Employee Info/Blind Census_Cumberland House.xls`, `Contracts/W9 Ecolab USA Inc 2022.pdf`, `PHVIF II Knoxville, LLC - EIN (2018 06 18).PDF`, `PHVIF II Knoxville, LLC - W9 (2018 06 22).pdf`), cell-level inspection uncovered **4 additional files that MUST be blocked**:

1. **`Asset Sale/00. Archive/Cumberland House Knoxville - Sale Analysis (2022 09 01).xlsx` (`v1`) — BLOCK!**
   - `v1` is a wrong-property template cloned from **DoubleTree by Hilton Biloxi, MS (`PHG Biloxi`)** and **Element Round Rock**, AND its `Capital` and `PHG Biloxi` tabs contain **named individual LP investors and personal IRA account titles** (e.g., individual investor names + `IRA`).
   - **Safe Replacement**: Stage **`Cumberland House Knoxville - Sale Analysis (2022 09 01)v2.xlsx` (`v2`)** instead. `v2` is 100% `PHVIF II Knoxville, LLC` (`Tapestry Collection - Knoxville, TN`) and contains **zero individual investor names**.
2. **`Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/10. Insurance/Starr Loss Run as of 9-16-25 - Cumberland.xlsx` — BLOCK!**
   - Contains named employee Workers' Compensation (`WC Clm Type = MO / IN`) medical injury claims (`Carpal Tunnel Syndrome`, `Sprain or Tear`, `Laceration`, `Pd Med` amounts) and named GL claimants (including a `Death` claim).
3. **`Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/10. Insurance/Starr Loss Run as of 9-16-25.xlsx` — BLOCK!**
   - `As of 07-22-2025` version of the same Workers' Comp / GL loss run with named employee medical claims and named claimants.
4. **`Asset Sale/08. Closing/Tapestry Cumberland House - Signature Packet (Kevin M. Cadin).pdf` — BLOCK / OMIT!**
   - Skipped/blocked per signature-packet firewall rule; all executed authority and settlement figures are in `Fully Executed Closing Statement 251123.pdf` and `11. Consent/PHVIF II Knoxville, LLC - Written Consent (sale).docx(204326615.1).docx`.

### 1.2 Archive Zip Timestamp (`mtime`) Anomalies
When `stage_guard.py` enforces `mtime <= T0`, builders must account for 3 archive timestamp quirks:
1. **`Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf`**: Zip `mtime` is **`2026-08-28`**, whereas the Cadence Bank letter itself is explicitly dated **`September 29, 2025`** (`Effective Date: 10/2/2025`). Set `document_date_override = "2025-09-29"` and normalize staged file `mtime` for `T0 >= 2025-09-29`.
2. **`Asset Sale/08. Closing/Fully Executed Closing Statement 251123.pdf`**: Zip `mtime` is `2025-11-06`, while the settlement statement was printed and executed on **`10/2/2025 01:31 PM`** (`251123` is **Tennessee Valley Title File Number `251123`**, NOT November 23, 2025!). Set `document_date_override = "2025-10-02"` for post-closing `T0 = 2025-10-23` tasks; **never** stage in pre-closing `T0 <= 2025-10-01` tasks.
3. **`Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Licenses/Notice of Transfer 2022-6-7 (1).pdf`**: June 7, 2022 document with zip `mtime = 2025-11-24`. Omit or apply `document_date_override = "2022-06-07"`.

### 1.3 `xl.py` XML Namespace Quirk on Three 2025 Financial Workbooks
- `Cumberland House Knoxville July 2025 T12.xlsx`, `Cumberland House Knoxville May 2025 Act-Fcst.xlsx`, and `Cumberland House Knoxville May 2025 T12.xlsx` serialize `<x:workbook xmlns:x="http://schemas.openxmlformats.org/spreadsheetml/2006/main">` with prefixed `x:` namespace tags and a leading UTF-8 BOM in `xl/workbook.xml`.
- Because `_shared/xl/xl.py` matches unprefixed `<sheet\b`, `Book(...).sheets` returns `[]` on those three files. Oracles and verifiers should read them via `openpyxl` or namespace-agnostic `xml.etree.ElementTree` (or widen `xl.py`'s `<sheet` regex to `<(?:\w+:)?sheet\b`).

---

## 2. Chronological Forensic Deal Walk & Verified Ground-Truth Math

### 2.1 September 2022 Aborted `$29.0M` Sale Analysis (`Sale Analysis (2022 09 01)v2.xlsx`)
- **Context**: Post-COVID / post-Tapestry conversion valuation check (`Analysis!C9 = 44864 = 2022-10-30` anticipated payoff date; `C7 = 129` keys legacy DealCloud pull vs `130` actual physical rooms).
- **Math (`Analysis` & `Capital` tabs)**:
  - Gross Sale Price: **`$29,000,000.00`** (`$224,806.20/key` on 129 keys)
  - Debt Payoff (`JUL 2022` `BS_DB` pull): **`-$20,461,974.59`**
  - Broker Fee (`2.00%` flat in `v2` vs `1.0%` up to `$29M` + `5.0%` above `$29M` in `v1`): **`-$580,000.00`**
  - Legal `-$50,000.00` + Accrued Property Taxes `-$150,716.23` = Net Closing Proceeds **`$7,757,309.18`**
  - Plus `JUL 2022` Working Capital `+$264,661.42` **minus `Fund Loans` (`Capital!H14` `Due to Fund`) `-$611,629.00`** = Net Sale Proceeds **`$7,410,341.60`**.
  - Against `-$12,033,444.07` cumulative contributions (`-$11,088,169.12` net of `+$945,274.95` April 16, 2020 PIP draw), selling at `$29.0M` yielded **`-$3,677,827.52` net loss**, **`-9.91%` XIRR**, and **`0.694x` Equity Multiple** — explaining why Peachtree aborted the 2022 sale and executed Cadence Bank Loan Amendments #4 (`Jan 9, 2023`) and #5 (`Jul 27, 2023`).

### 2.2 May–September 2024 All-Equity DST Syndication `.xlsm` Models (`2024-05-22` -> `2024-09-16`)
Peachtree next underwrote syndicating Cumberland House (`130` keys, `0%` LTV all-equity) into a Delaware Statutory Trust (`TAP - Knoxville, TN - DST Model (2024 05 22).xlsm` -> `(2024 09 16).xlsm`):

| Parameter / Output | `2024-05-22` Model | `2024-09-16` Model | Exact Cell (`09-16`) |
|---|---:|---:|---|
| Pricing Guidance | `$33,250,000.00` | **`$38,000,000.00`** | `Assumptions!D6` |
| Purchase Price to Fund II | `$31,700,000.00` | **`$33,850,000.00`** | `Assumptions!D8` (`$260,384.62/key`) |
| Bridge Carry Cost | `$1,328,145.30` (`Carry`) | **`$315,201.95`** (`Ameris Carry`) | `Assumptions!D9` (`90%` Ameris `@ 8.25%` + `10%` PHG `@ 10.0%`, 8-mo ramp) |
| Additional Trust Reserves | `$1,560,000.00` | **`$2,175,000.00`** | `Assumptions!D10` |
| Ongoing Trust Reserves | `$275,000.00` | **`$275,000.00`** | `Assumptions!D20` (Total Initial Reserve = `$2,450,000`) |
| Organizational / Closing / Legal / DD | `$675,000 + $425,402` | **`$675,000 + $450,047.21`** | `Assumptions!D11:D13, D16` |
| Acquisition Fee to Peachtree | `3.00%` (`$951,000`) | **`2.85%` (`$964,725.00`)** | `Assumptions!C15:D15` |
| Upfront DST Syndication Load | `9.90%` (`$4,052,186.65`) | **`9.65%` (`$4,133,956.84`)** | `Assumptions!C21:D21` |
| **Total DST Investor Equity Raised** | `$40,966,733.95` | **`$42,838,931.01`** | `Assumptions!D23` (**`$329,530.24/key`**) |
| Hold Period / Terminal Exit Cap | `9 Years` / `9.00%` | **`10 Years` / `8.50%`** | `Inv Analysis!D5:M5`, `Assumptions` |
| Year-3 (2027) 7-Yr FRCM Soft-Goods Capex | `$2,600,000` (`$20k/key`) | **`$2,860,000.00`** (`$22k/key`) | `Reserve Schedule` (`65` rooms displaced 2 mos -> Yr-3 Occ **`68.38%`** vs `74.50%`!) |
| Sculpted AMF & Master Tenant Splits | Avg `2.0%` each | **`0.65%` Yr 1, `0.40%` Yr 3, `2.00%` 10-yr avg** | `MT & AMF Inputs` (`10-yr sum = $2,010,768.63` each!) |
| Year-1 Investor Distribution / CoC | `$2,458,200` (`6.00%`) | **`$2,570,705.61` (`6.0009%`)** | `Inv Analysis!D35:D36` |
| Year-10 Terminal Value (`8.50%` on `$3,730,809.29` Adj NOI) | — | **`$43,891,873.99`** | `Inv Analysis!M12, M24` (less `5%` disp cost `-$2,194,593.70` + `+$2,660,092.59` reserve cashout) |
| **DST Investor Net IRR / Equity Multiple** | `6.14%` / `1.54x` | **`6.6803%` / `1.6624x`** | `Inv Analysis!C38:C39` |
| **Subordinate `3%` Disposition Fee Gate** | — | **`PASS`** (`$1,518,441.87 > $1,316,756.22`) | `Inv Analysis!C42:C45` |

- **Hidden Model & Legal Defects Found in `DST Model (2024 09 16).xlsm`**:
  1. **Live `#REF!` / `#VALUE!` / `#DIV/0!` Cells**: `Summary!L30:Q33, N34, J60:P66`, `DST!D17:D21, K7:K23, O7:O21, F42:Q72`, `Early Sale!C14:J18, D48, E58, F68, G78, H88`, `Detailed Cost!D35:E36`, `BS!L14, L21, L31, L33`, and `Distributions!B16:E16` contain live formula errors from deleted debt rows.
  2. **Omitted `1.0%` Cadence Prepayment Penalty**: Under Cadence Bank's **Fifth Amendment (`July 27, 2023`, `§2(e)`)**, prepaying the loan on or before **August 31, 2025** incurs a **`1.0%` Prepayment Make-whole Fee** (`~$194k–$196k`) *unless* sold to a *"bona-fide third party purchaser"* — an affiliate-sponsored DST transfer in late 2024 does not qualify for the third-party exemption.
  3. **Severe GP/LP Fiduciary Conflict**: Peachtree affiliates capture **`$6,303,018.48`** in gross fees/splits (`$964,725` acq fee + `$2,010,768.63` 10-yr AMF + `$2,010,768.63` 10-yr MT + `$1,316,756.22` 3% disp fee), while Fund II LPs receive only `$33,850,000` gross (`-$2,835,500` less than the `$36,685,500` net-of-broker third-party sale in 2025!).

### 2.3 2021–2025 Operating Performance, STR Benchmarking & T-12 Tax Accrual Distortion
- **Multi-Year P&L Trajectory** (all DD P&Ls adjusted to `3.0%` Mgmt Fee, `4.0%` FF&E Reserve, excluding non-op owner expenses):
  - **`2021 Actual`**: Occ `41.3%`, ADR `$162.10`, RevPAR `$66.15`, Total Rev **`$3,758,715`**, GOP `$1,469,962`, EBITDA **`$1,361,440`** (aided by `-$382,704` non-op grant/PPP income in Aug & Nov 2021!), NOI **`$1,211,091`**.
  - **`2022 Actual`**: Occ `63.5%`, ADR `$169.75`, RevPAR `$107.41`, Total Rev **`$6,058,536`**, GOP `$2,770,831`, EBITDA **`$2,162,608`**, NOI **`$1,920,266`** (note `Total Leases` jumped from `$228–$253/mo` in Jan–Jun 2022 to `$4,416–$4,454/mo` in Jul–Dec 2022 when the `$4,165/mo` Shailesh Patel parking lease began!).
  - **`2023 Actual`**: Occ `72.3%`, ADR `$185.39`, RevPAR `$133.19`, Total Rev **`$7,550,017`**, GOP `$3,491,203`, EBITDA **`$2,925,738`**, NOI **`$2,623,737`**.
  - **`2024 Actual`**: Occ `73.7%`, ADR `$190.26`, RevPAR `$139.81`, Total Rev **`$7,953,270`**, GOP `$3,726,488`, EBITDA **`$3,354,849`**, NOI **`$3,036,718`**.
  - **`2025 Budget` (`2025 Business Plan.pdf` matches)**: Total Rev **`$8,175,857`**, EBITDA **`$3,294,187`**, NOI **`$2,967,153`**.
  - **`May 2025 Act-Fcst` (`5+7`)**: Occ `74.1%`, ADR `$199.23`, RevPAR `$147.11`, Total Rev **`$8,299,872`**, GOP `$3,992,524`, Taxes `$353,252`, EBITDA **`$3,316,632`**, NOI **`$2,984,637`**.
  - **`July 2025 T12` (`Aug 2024–Jul 2025 Actual`)**: Rooms Sold `33,619` / `47,450`, P&L Occ `71.2%` (vs `TYSCH-20250700` STR Occ **`70.8514%`**, Comp Set `71.18%`, `MPI = 99.53`, `ARI = 94.89`, `RGI = 94.45`), ADR `$198.97` (STR `$198.96`), RevPAR `$140.97` (STR `$140.96`), Rooms Rev `$6,689,105`, F&B Rev `$667,399`, Other Rev `$643,065`, **Total Hotel Revenue = `$7,999,568`** (exact match to `Final Sales Analysis.xlsx!D28`!), GOP `$3,700,804`, `3%` Mgmt Fee `$239,987`, Broker-Adjusted EBITDA **`$3,225,898`** (vs `$3,072,503` unadjusted internal EBITDA in `Final Sales Analysis.xlsx!D29`, a `-$153,395` internal owner/4%-mgmt-fee gap -> `$2,752,520.28` internal NOI = `7.439%` exit cap at `$37.0M`), Broker NOI **`$2,905,916`**.
- **Smoking-Gun T-12 Property Tax Accrual Distortion**:
  - In `July 2025 T12.xlsx` Row 43 (`Total Taxes`), **`E43 (Nov 2024) = -$50,509`** and **`F43 (Dec 2024) = -$101,107`** (`-$151,616` combined negative expense credits!), artificially depressing trailing-12 property taxes to **`$147,028`** (`1.8%` of revenue).
  - Cross-checking actual municipal/county bills in `06. Taxes/` (`Knoxville 2022.pdf`, `Knoxville 2023.pdf`, `Knoxville 2024.pdf`, `Appeal Summary.pdf`):
    - **Knox County Real Estate (`#094MG-021`)**: Appraised `$16,987,400` -> `40%` Assessed `$6,794,960` `@ $1.5540/$100` = **`$105,594.00/yr`** (constant 2022–2025 4-year cycle; 2022–2023 appeal achieved `$0` reduction).
    - **City of Knoxville Real Estate (`#538774`)**: Assessed `$6,794,960` `@ $2.1556/$100` = **`$146,472.16/yr` gross levy**, or **`$145,007.44/yr` with 1% early-payment discount** (`-$1,464.72` discount paid `10/25/2024`).
    - **Knox County Personal Property**: **`$1,221.00/yr`** (`Knoxville 2024.pdf`).
    - **City of Knoxville Personal Property**: **`$1,694.37/yr`** (`Knoxville 2024.pdf`).
    - **True 2024 Annual Statutory Property Tax Run-Rate**: **`$253,516.81`** (with 1% City discount) or **`$254,981.53`** (gross levy) — proving T-12 EBITDA/NOI is overstated by **`+$106,488.81`** (`+$107,953.53` gross)!

### 2.4 Neighbor Arbitrage Discovery, 4-Round LOI Chain, Broker Fee Conflict & Pre-Cured Exit PIP
1. **Why Buyer Paid `$37.0M` Pre-Emptively & Closed in 17 Days (`Parking Lease_Cumberland.pdf`)**:
   - `12. Contracts/Parking Lease_Cumberland.pdf` reveals that **`Shailesh Patel` (`Sachchidanand Hotel WFP RE LLC`)** owned the entire adjacent block (`1100, 1104, 1110, 1114 Clinch Ave & 0 Eleventh St`) and leased overflow parking to Cumberland House (`$25,000` for Jul–Dec 2022).
   - Knowing the hotel's parking constraint and peak October UT Vols football cash flows (`~$1.05M` revenue / `~$568k` EBITDA in October alone!), Shailesh Patel (`The 9 Group`, assigning to **`Sachchidanand 1109 LLC`**) pre-empted HWE's `August 14, 2025` Call For Offers on `August 12, 2025` and exercised early closing on **October 2, 2025** to capture 30 of 31 days of October UT football profits!
2. **4-Round LOI Track-Changes Chain (`04. LOI/*.docx` `<w:del>`/`<w:ins>` -> Executed PDF)**:
   - **Round 1 (`2025-07-21` Buyer Initial)**: `$35,000,000`, `$200,000` refundable EM, `90d` DD + `90d` close, **contingent on 15-year Hilton Tapestry license at reasonable PIP**.
   - **Round 2 (`2025-07-25` Peachtree Redline)**: `$38,000,000`, `$380,000` **Day-1 non-refundable EM** + `$500,000` post-DD EM, `45d` DD + `30d` close, **striking the Hilton franchise contingency**.
   - **Round 3 (`2025-07-28` Buyer Redline)**: `$36,500,000`, `$365,000` Day-1 non-refundable EM, adding `$500,000` 30-day closing extension + **right to close earlier after September 1, 2025** (the exact day Cadence Bank's `1.0%` prepayment make-whole expired under `5th Amendment §2(e)`!).
   - **Round 4 (`2025-08-12` Executed LOI)**: **`$37,000,000`** (`$284,615/key`), `$370,000` Day-1 hard EM + `$500,000` post-DD EM, `45d` DD + `30d` close, early close option intact.
3. **Three Competing Broker Fee Figures (Decoy Trap)**:
   - `2022 Sale Analysis`: `1%` to `$29M` + `5%` above `$29M` (`v1`) or `2.0%` (`v2`).
   - `05. PSA/Cumberland House Knoxville - Disposition Contract Request.docx` (Aug 15, 2025 internal memo): Erroneously lists **`0.75%`** (`$277,500`), `August 12, 2024` LOI year typo, and `First American Title Company`.
   - **Authoritative Executed Contract (`01. Broker Related/Listing Agreement/HWE ... 5.6.25 Final Fully Executed.pdf`, Exhibit B) & HWE Sept 29, 2025 Invoice**: **`0.85%` (`85 bps`) of Gross Purchase Price = `$314,500.00`** (`List Price` was `$37,500,000`).
4. **Inspection Period Contracts, Expired Elevator Permits & Pre-Cured Exit `PIP-010378`**:
   - **Mandatory Contract Assumptions (`PSA §4(e)` & `§13(a)`)**: Purchaser must assume contracts not terminable without penalty on `<= 60` days' notice — notably **`GuestTek`** (`90 days` notice, `$1,805/mo`) and **`MOOD Media`** (`90 days` notice, `$105.51/mo`), plus active `Tritex` (5-yr term to `2026-03-19`, 60-day notice), Jan 10, 2025 `Johnson Controls` life-safety agreement, and `UT` / `UT Athletics` preferred hotel agreements (`60 days`).
   - **Expired State Elevator Permits vs. Renewed Health Permits**: All **3 TN Conveyance Operating Permits (`#034573`, `#034574`, `#034575`) expired `09/30/2025`** (2 days before closing!). By contrast, `FKX-Health-State EXP 6-30-2025.pdf` is a decoy superseded by `FKX-Health Permits (Bar-Hotel-Restaurant)-State Exp 6-30-2026.pdf`.
   - **Exit `PIP-010378` (`04/23/2025`) Pre-Cure**: Triggered by `10/24/2024` QA (`90.48%` Outstanding, `-6.30` pts for missing luggage racks in all rooms), Hilton's Change-of-Ownership PIP had **6 physical items** + a **2020 FRCM renovation baseline** (mandating 7-year soft goods in **2027**). On **`2025-04-24`** (`Cumberland Knoxville Capex.xlsx` Row 4, 1 day after PIP issuance!), Seller approved **`$8,780.11`** for `'Luggage racks - brand requirement, none currently in hotel'` (part of `$119,656.69` 2025 capex alongside `$51,921.00` dual boilers, `$40,033.83` 3rd-floor 10-room pipe burst, and `$3,620.00` 32 fire extinguishers), leaving **5 uncured physical PIP items** assumed by Purchaser under `PSA §24`.

### 2.5 Exact October 2, 2025 Closing Settlement Walk (`Fully Executed Closing Statement 251123.pdf`)
- **Escrow Agent**: Tennessee Valley Title Insurance Co. (`File Number: 251123`, printed `10/2/2025 01:31 PM`; **Settlement & Disbursement Date = `10/02/2025`**; `Cut-Off Time = 11:59 PM Oct 1, 2025` per `PSA §3(a)`).
- **Purchase Price & Transfer Tax Typo**:
  - Gross Price = **`$37,000,000.00`** (`$35,143,000.00` Real Property + `$1,857,000.00` FFE per `PSA §2(c)`).
  - Buyer Financing: Tennessee State Bank (`$28,114,400` RE loan + `$1,485,600` FFE loan = `$29,600,000`, `80.0%` LTC).
  - Buyer Earnest Money Credit: `$370,000.00` Initial Deposit + `$41.05` escrow interest (`$500,000` Additional Deposit bypassed via early close!).
  - Page 3 prints a clerical label typo `Real Estate Purchase Price ($35,153,000.00)` on State Transfer Tax while charging Buyer **`$130,029.10`** (`= $35,143,000 * $0.0037`, proving the tax formula used `$35,143,000`).
- **Exact Seller Credits & Debits Walk to `$17,500,085.38`**:
  - Gross Price (`RE + FFE`): **`+$37,000,000.00`**
  - 2025 Property Tax Prorations (`274 / 365` days, Jan 1–Oct 1):
    - Knox County RE (`$105,594.00/yr`): `-$79,267.82`
    - City of Knoxville RE (`$145,007.44/yr` 1%-discounted 2024 bill): `-$108,854.90`
    - Knox County PP (`$1,221.00/yr`): `-$916.59`
    - City of Knoxville PP (`$1,694.37/yr`): `-$1,271.94`
    - **Subtotal Tax Proration (`Final Sales Analysis!H12`)**: **`-$190,311.25`**
  - Schedule A Operational Allocations (`True Up Date: 12/1/2025`):
    - Prepaid Annual Contracts (`PPD1–PPD6`, 6 items): `+$3,568.82`
    - Monthly Vendor Contracts (`CON1–CON22`, 22 items): `+$13,525.08`
    - House Banks (`+$2,500.00`) + Unopened F&B/Supplies Inventory (`+$35,924.74`) + City Ledger `<60d` (`+$149,259.14`) + Guest Ledger (`+$8,334.62`) + CC Receivable (`+$5,850.25`): `+$201,868.75`
    - Less Advance Deposits (`-$42,428.69`) & 3 Gift Certificates `@ $149` (`-$447.00`): `-$42,875.69`
    - Less `50%` of Oct 1 Closing-Night Room Revenue (`50% * $15,856.89` per `PSA §3(g)`): `-$7,928.45`
    - **Subtotal Operational Prorations (`Final Sales Analysis!H13`)**: **`+$168,158.51`**
  - **Cadence Bank Payoff (`Loan #11 000107007`)**:
    - Sept 29 Payoff Quote eff. `10/02/2025`: Principal `$19,048,880.92` + Interest `$75,666.38` = **`$19,124,547.30`**, Actual/360 Per Diem `@ 6.50%` = **`$3,439.38/day`**.
    - Actual Closing Wire: **`-$19,127,986.88`** (`= $19,124,547.30 + $3,439.38` [1 extra day per diem for afternoon wire cutoff -> Oct 3 receipt] `+ $0.20`).
  - Transaction Costs: HWE Commission **`-$314,500.00`** (`0.85% * $37.0M`), Maynard Nexsen Seller Legal **`-$32,000.00`**, Seller Title/Recording (`$3,000` half-closing fee per `PSA §9(a)(v)` + `$75` + `$150` + `$50`) **`-$3,275.00`**.
  - **Balance Due TO Seller (Wire Disbursed)**: **`$17,500,085.38`** (`$37,218,962.65` credits `- $19,718,877.27` debits).

### 2.6 Real Forensic Accounting Bugs in `Final Sales Analysis.xlsx` (`mlarre - 10/2/2025 4:44:26 PM`)
1. **`'PS BS'` Out of Balance by `$45,143.00`**: `Total Assets (E27) = $36,998,075.00` vs `Total Liabilities & Equity (E59) = $37,043,218.00` (caused by `NET PROFIT $1,279,784` vs `Peachtree recorded Net Profit $1,234,641`, a `$45,143` mismatch).
2. **`$1,682,990.00` Book NWC Double-Counting (`H18` vs `H12:H13`)**:
   - `SALES ANALYSIS!H18` (`= SUMIFS('PS BS'!E3:E51, C3:C51, "Asset") - SUMIFS('PS BS'!E3:E51, C3:C51, "Liability") = $2,163,296 - $480,306 = +$1,682,990.00`) adds book working capital straight onto the `$17,500,085.38` Closing Statement wire (`$19,183,075.38` Available `- $350,000` General Holdback = `$18,833,075.38` Net Available Proceeds; note `PSA §7(d)(ii)` caps Seller survival liability at `$25,000`).
   - **Double-Counted Assets (`+$193,133.14`)**: `House Bank ($2,500)`, `Guest Ledger ($25,824)`, `City Ledger <60d sold at closing ($149,259.14` out of `$468,942` total book City Ledger; Seller retains only `>60d = $319,682.86`!), `F&B Inventory ($2,050)`, and `Prepaid Other ($13,500)` were **already conveyed/settled in `H13`**!
   - **Double-Deducted Liabilities (`-$186,016.00`)**: `Accrued Property Taxes ($175,085)` and `Advance Deposit Ledger ($10,931)` were **already paid/credited to Buyer in `H12` (`-$190,311.25`) and `H13` (`-$42,875.69`)**!
3. **Unaccrued Closing Utility Liabilities (`'PS BS'!E42 Accrued Utilities = $0.00`, Schedule A Utilities = `$0.00` pending `12/1/2025` True-Up)**:
   - `KUB 09.17.25.pdf`: **`$23,889.00`** (`$23,888.59 + $0.41`) auto-drafting **`10/06/2025`** for `08/15–09/15` Electric (`$13,704.10`) and `08/19–09/17` Gas/Water/Wastewater/Fire (`$10,184.49`), PLUS **`16` unbilled days of Electric (`09/16–10/01`)** and **`14` unbilled days of Gas/Water/Sewer/Fire (`09/18–10/01`)** (`~$12,171.63` at Sept daily billing rates).
   - `WM 09.16.25.pdf`: **`$1,327.07`** unpaid (`$399.59` past-due Seller balance + `$9.99` late fee + `$917.49` Oct 1–31 dumpster service, of which `1/31 = $29.60` is Seller's and `30/31 = $887.89` is Buyer's).

### 2.7 Entity Governance & Full-Cycle 2018–2025 Equity Cash-Flow Tie-Out
- **SPV Governance (`PHVIF II Knoxville, LLC - Operating Agreement (2018 07 19) Executed.pdf` & `Org Chart (2018 07 30).pdf`)**:
  - `PHVIF II Knoxville, LLC` is a **100% single-member Georgia LLC** (`0%` SPV-level promote) owned by **`Peachtree Hotel Value & Income Fund General Partnership II, GP`**, which is owned **`63%`** by `PHVIF II, LP`, **`1%`** by `PHVIF II RIA, LP`, and **`36%`** by `PHG V&I Core Investor II, LP` (each `99%` Limited Partners / `1%` `PHG Value & Income Fund II GP, LLC`).
- **Exact Penny Bridge Across 2018 Closing -> 2022 `Capital` Tab -> 2025 `'PS BS'` -> 2025 XIRR Table**:
  - **Aug 10, 2018 Acquisition (`2018 Closing Statement`)**: `$15,100,000` price + `$976,902.69` CMBS defeasance/Aug interest, funded by **`$8,332,047.00` Day-1 Equity** (`$250,000` deposit + `$8,082,047` closing wire = `Final Sales Analysis!L10`) and `$19,440,000` SBT loan (`$8,878,816.60` funded at close + `$10,406,523.40` PIP holdback; upsized to `$21,332,443` in Apr 14, 2020 Mod #1; `$950,000` 0% Marriott termination note signed Oct 31, 2019 maturing Aug 2, 2025; modified to `$20,012,787.03` `@ 6.50%` on Jul 27, 2023 in Mod #5).
  - **Apr 2020 PIP Draw Netting**: `2020-04-16` PIP loan reimbursement `+$945,274.95` netted against `2020-04-01` (`-$250,000.00`) and `2020-04-09` (`-$46,512.86`) equals **`+$648,762.09`** (`Final Sales Analysis!M21`).
  - **Gross-vs-Net `'PS BS'` Equity Proof**: `'PS BS'` reports `$11,525,569.12` Owner Contributions and `-$2,042,225.56` Owner Distributions vs `-$12,574,331.21` Contributions and `+$3,090,987.65` pre-exit Distributions in `SALES ANALYSIS`. Both differ by the **exact same `$1,048,762.09`** (`$648,762.09` Apr 2020 net PIP draw + `$400,000.00` Aug/Oct 2023 round-trip), leaving **identical net pre-exit invested equity of `$9,483,343.56`**!
  - **Full-Cycle Reported Returns (`2018-08-31` to `2025-10-02`, 26 dated entries)**: Total Contributions **`-$12,574,331.21`**, Total Distributions **`+$21,924,063.03`**, Net Profit **`+$9,349,731.82`**, Gross XIRR **`10.0065%`**, Equity Multiple **`1.7436x`**.
  - **Posed Fund-Level European Waterfall (`8.0%` Actual/365 Compounded Pref, `100%` ROC, `80/20` LP/GP Promote)**: Cumulative 8% Pref = **`$7,036,085.78`**, Return of Capital = **`$12,574,331.21`**, Residual Above 8% = **`$2,313,646.04`**, GP `20%` Promote = **`$462,729.21`**.

---

## 3. Summary of Pitched Tasks (`pitches_shard4_exit.json`)

| Pitch ID | Slug | Role | `T0` Date | Core Deliverable & Disjoint Scored Focus |
|---|---|---|---|---|
| **`S4-P1`** | `knox-exit-01-dst-syndication-rollforward` | `step` | `2024-09-18` | `.xlsm` DST roll-forward (`05-22 -> 09-16`), circular Ameris carry (`$315.2k`), `$42.84M` raise, Yr-3 FRCM displacement (`68.38%`), `6.68%` IRR, `3%` disposition-fee `PASS` gate. |
| **`S4-P2`** | `knox-exit-02-seller-underwriting-normalization` | `step` | `2025-08-20` | Buyer IC T-12 normalization: Nov/Dec 2024 `-$151.6k` negative tax accrual reversals vs `$253.5k/$255.0k` 4-bill run-rate, STR `70.85%` vs P&L `71.2%` OOO gap, normalized cap rate. |
| **`S4-P3`** | `knox-exit-03-inspection-dd-contracts-pip-exposure` | `step` | `2025-09-28` | Inspection DD legal/technical audit: `>60d` mandatory contract assumptions (`GuestTek`, `MOOD Media`), 3 expired `9/30/2025` elevator permits, pre-cured `$8,780.11` luggage racks on `PIP-010378` (`5` uncured items). |
| **`S4-P4`** | `knox-exit-04-early-closing-settlement-proration` | `step` | `2025-10-01` | Pre-closing settlement construct (**no Closing Statement staged**): `$35.143M/$1.857M` split, `$130,029.10` TN tax, `$370k` early-close EM, `0.85%` (`$314.5k`) vs `0.75%` memo decoy, `274/365` tax proration (`-$190,311.25`), `$3,439.38` per diem & Oct 3 payoff (`$19,127,986.68`). |
| **`S4-P5`** | `knox-exit-05-post-closing-nwc-double-count-audit` | `step` | `2025-10-23` | Post-closing Fund Controller audit: `File #251123` vs `10/02/2025` close, `$45,143` `'PS BS'` imbalance, `$193.1k` asset / `$186.0k` liability NWC double-counting, `$23,889` KUB + stub & `$1,327.07` WM `12/1/2025` true-ups. |
| **`S4-P6`** | `knox-exit-06-strategic-hold-dst-sale-counterfactual` | `step` | `2025-08-14` | LPAC fiduciary decision: 4-round LOI track-changes (`$35M->$38M->$36.5M->$37M`), `+$2.84M` Fund II LP cash advantage over DST vs `$6.30M` Sponsor DST fee conflict, `ACCEPT_37M_PREEMPTIVE_SALE`. |
| **`S4-P7`** | `knox-exit-07-spv-entity-waterfall-and-capital-ledger` | `step` | `2025-10-23` | Full-cycle 2018–2025 capital ledger & waterfall: 0%-promote single-member SPV proof, `$1,048,762.09` `'PS BS'` equity bridge, `-$611,629` `Due to Fund` audit, `10.0065%` XIRR / `1.7436x` EM, `63%/1%/36%` feeders + posed 8% pref / `80-20` promote (`$462,729.21` carry). |
| **`S4-P8`** | `knox-exit-08-cradle-to-grave-lifecycle-synthesis` | `long_horizon_synthesis` | `2025-10-23` | Cross-era 2018–2025 flagship post-mortem: `$15.10M` purchase + `$976.9k` defeasance + `$950k` Marriott LD note + 5 SBT/Cadence loan mods (`$19.44M->$21.33M->$20.01M->$19.05M`) + `$37.0M` exit attribution. |
