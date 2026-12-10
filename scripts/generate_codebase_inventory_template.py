#!/usr/bin/env python3
"""Generate the Company Codebase & Engineering Data Inventory Excel template (.xlsx).

Produces a polished, 3-tab workbook styled for Google Sheets and Excel:
  1. Read Me
  2. EXAMPLE - Filled Out (Meridian FleetOS, Inc. — fictional B2B SaaS)
  3. Inventory_COMPANYNAME (blank form with shaded input fields & dropdowns)
"""

from __future__ import annotations

import math
import pathlib
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

OUT_PATH = pathlib.Path("templates/Company_Codebase_Data_Inventory_Template.xlsx")

# Styling palette — clean, executive, easy to read in both Excel & Google Sheets
NAVY = "1B2A4A"
SLATE = "2C446E"
SUBHEADER_BG = "DCE6F2"
SECTION_BG = "E8EEF6"
INPUT_BG = "F2F7FD"
EXAMPLE_ACCENT_BG = "FFF8E7"
ZEBRA_BG = "F9FBFD"
WHITE = "FFFFFF"
BORDER_COLOR = "CBD5E1"
DARK_BORDER = "94A3B8"
TEXT_DARK = "0F172A"
TEXT_MUTED = "475569"

FONT_FAMILY = "Calibri"

THIN_SIDE = Side(border_style="thin", color=BORDER_COLOR)
MED_BOTTOM = Side(border_style="medium", color=SLATE)
BOX_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
HEADER_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=MED_BOTTOM)

FILL_NAVY = PatternFill("solid", fgColor=NAVY)
FILL_SLATE = PatternFill("solid", fgColor=SLATE)
FILL_SUBHEADER = PatternFill("solid", fgColor=SUBHEADER_BG)
FILL_SECTION = PatternFill("solid", fgColor=SECTION_BG)
FILL_INPUT = PatternFill("solid", fgColor=INPUT_BG)
FILL_EXAMPLE_NOTE = PatternFill("solid", fgColor=EXAMPLE_ACCENT_BG)
FILL_ZEBRA = PatternFill("solid", fgColor=ZEBRA_BG)
FILL_WHITE = PatternFill("solid", fgColor=WHITE)

FONT_TITLE = Font(name=FONT_FAMILY, size=16, bold=True, color=WHITE)
FONT_SUBTITLE = Font(name=FONT_FAMILY, size=10, italic=True, color=TEXT_MUTED)
FONT_SECTION = Font(name=FONT_FAMILY, size=11, bold=True, color=NAVY)
FONT_COL_HEADER = Font(name=FONT_FAMILY, size=10, bold=True, color=NAVY)
FONT_LABEL = Font(name=FONT_FAMILY, size=10, bold=True, color=TEXT_DARK)
FONT_BODY = Font(name=FONT_FAMILY, size=10, bold=False, color=TEXT_DARK)
FONT_HINT = Font(name=FONT_FAMILY, size=9, italic=True, color=TEXT_MUTED)
FONT_EXAMPLE_BANNER = Font(name=FONT_FAMILY, size=10, bold=True, color="92400E")

ALIGN_LEFT = Alignment(horizontal="left", vertical="top", wrap_text=True)
ALIGN_LEFT_MID = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _estimate_row_height(texts_and_widths: list[tuple[str, float]], min_h: float = 22.0, line_h: float = 14.5) -> float:
    max_lines = 1
    for text, width in texts_and_widths:
        if not text:
            continue
        eff_w = max(8.0, width - 3.0)
        lines = 0
        for para in str(text).split("\n"):
            lines += max(1, math.ceil(len(para) / eff_w))
        max_lines = max(max_lines, lines)
    return max(min_h, max_lines * line_h + 8.0)


def _style_range(ws, min_col: int, max_col: int, row: int, *, fill=None, border=None, font=None, alignment=None):
    for c in range(min_col, max_col + 1):
        cell = ws.cell(row=row, column=c)
        if fill is not None:
            cell.fill = fill
        if border is not None:
            cell.border = border
        if font is not None:
            cell.font = font
        if alignment is not None:
            cell.alignment = alignment


def _add_title_banner(ws, max_col: int, title: str, subtitle: str, *, is_example: bool = False) -> int:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    c1 = ws.cell(row=1, column=1, value=title)
    _style_range(ws, 1, max_col, 1, fill=FILL_NAVY, font=FONT_TITLE, alignment=ALIGN_LEFT_MID)
    ws.row_dimensions[1].height = 34

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    if is_example:
        _style_range(ws, 1, max_col, 2, fill=FILL_EXAMPLE_NOTE, font=FONT_EXAMPLE_BANNER, alignment=ALIGN_LEFT_MID, border=BOX_BORDER)
        ws.row_dimensions[2].height = 26
    else:
        _style_range(ws, 1, max_col, 2, fill=FILL_SECTION, font=FONT_SUBTITLE, alignment=ALIGN_LEFT_MID)
        ws.row_dimensions[2].height = 24
    return 4


def _add_section_header(ws, row: int, max_col: int, text: str) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max_col)
    ws.cell(row=row, column=1, value=text)
    _style_range(ws, 1, max_col, row, fill=FILL_SECTION, font=FONT_SECTION, alignment=ALIGN_LEFT_MID, border=HEADER_BORDER)
    ws.row_dimensions[row].height = 25
    return row + 1


# ---------------------------------------------------------------------------
# TAB 1: Read Me
# ---------------------------------------------------------------------------
def build_readme_tab(wb: openpyxl.Workbook) -> None:
    ws = wb.active
    ws.title = "Read Me"
    ws.views.sheetView[0].showGridLines = True

    col_widths = {1: 4, 2: 34, 3: 82}
    for col_idx, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.merge_cells("B1:C1")
    ws["B1"] = "Company Codebase & Engineering Data Inventory"
    _style_range(ws, 2, 3, 1, fill=FILL_NAVY, font=FONT_TITLE, alignment=ALIGN_LEFT_MID)
    ws.row_dimensions[1].height = 36

    ws.merge_cells("B2:C2")
    ws["B2"] = "How to fill this out. Read this once before you start — it should take about five minutes."
    _style_range(ws, 2, 3, 2, fill=FILL_SECTION, font=FONT_SUBTITLE, alignment=ALIGN_LEFT_MID)
    ws.row_dimensions[2].height = 24

    r = 4

    def section(title: str):
        nonlocal r
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        ws.cell(row=r, column=2, value=title)
        _style_range(ws, 2, 3, r, fill=FILL_SECTION, font=FONT_SECTION, alignment=ALIGN_LEFT_MID, border=HEADER_BORDER)
        ws.row_dimensions[r].height = 25
        r += 1

    def para(text: str, bold: bool = False):
        nonlocal r
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        ws.cell(row=r, column=2, value=text)
        _style_range(ws, 2, 3, r, font=(FONT_LABEL if bold else FONT_BODY), alignment=ALIGN_LEFT)
        ws.row_dimensions[r].height = _estimate_row_height([(text, col_widths[2] + col_widths[3])], min_h=20)
        r += 1

    def kv(left: str, right: str, shaded: bool = False):
        nonlocal r
        ws.cell(row=r, column=2, value=left)
        ws.cell(row=r, column=3, value=right)
        fill = FILL_ZEBRA if shaded else FILL_WHITE
        _style_range(ws, 2, 2, r, fill=fill, font=FONT_LABEL, alignment=ALIGN_LEFT, border=BOX_BORDER)
        _style_range(ws, 3, 3, r, fill=fill, font=FONT_BODY, alignment=ALIGN_LEFT, border=BOX_BORDER)
        ws.row_dimensions[r].height = _estimate_row_height([(left, col_widths[2]), (right, col_widths[3])], min_h=22)
        r += 1

    section("What this is")
    para(
        "This workbook builds a shared, technical picture of your company's codebase and surrounding engineering data. "
        "Frontier AI labs evaluate software companies very differently from generic document repositories: a raw snapshot of "
        "current source code is only a fraction of the value. What matters most is the full lineage — how long the codebase has "
        "existed, how many real engineers built and reviewed it, which systems and runtimes it runs on, whether it boots and passes "
        "tests locally, and the PRs, bug tickets, architecture docs, incident postmortems, infrastructure-as-code, and security "
        "fixes tied to it."
    )
    para(
        "Be generous and be specific. The most common mistake is listing only your main application repo while forgetting Terraform/IaC, "
        "retired v1 monoliths, PR review threads, Jira/Linear bug histories, pentest reports, and staging test fixtures. The second most "
        "common is writing 'AWS + our backend' instead of naming the exact languages, frameworks, databases, and cloud services."
    )
    r += 1

    section("The three tabs in this workbook")
    kv("1. Read Me", "This tab. What frontier AI labs look for in a codebase, how to fill out the form, and what a strong submission looks like.", shaded=True)
    kv("2. EXAMPLE - Filled Out", "A completed form for a fictional SaaS company, Meridian FleetOS, Inc. Nothing in it is real — use it purely as your yardstick for the level of technical specificity that moves deals fast.")
    kv("3. Inventory_COMPANYNAME", "The blank form. Complete the shaded fields and send it back. Rename the tab to your company name if you like.", shaded=True)
    r += 1

    section("How to fill it out")
    steps = [
        ("1. Skim the Example tab first.", "Spend two minutes on 'EXAMPLE - Filled Out'. It shows the exact units, dates, and level of honesty that save weeks of back-and-forth."),
        ("2. Complete the profile & lab-diligence blocks.", "Fill in company info, codebase age (oldest to newest commit), all-time contributor count, human vs. AI-generated code estimate, runtime/OS/cloud profile, test/Docker reproducibility, and IP/scrubbing constraints."),
        ("3. Fill out Table A — Repositories (one row per repo).", "List every active, internal, infrastructure, frontend, mobile, data, and retired/acquired repository. Include start/end dates (YYYY-MM), rough LOC, commit count, all-time committers, runtime, and whether it has ever been public."),
        ("4. Fill out Table B — Engineering, Infra & Ops Systems.", "One row per tool surrounding the code: GitHub/GitLab PRs, Jira/Linear, CI/CD, Terraform/K8s, Datadog/CloudWatch/Sentry, PagerDuty/postmortems, pentest reports, Notion/Confluence, Slack eng channels, and staging fixtures."),
        ("5. Write 2–4 paragraphs in the free-text box at the bottom.", "This is often the highest-signal section for AI labs: explain your gnarliest bugs, migrations, security incidents, domain complexity, and any real constraints upfront."),
        ("6. Send it back — estimates are totally fine.", "Rough numbers beat blank cells every time. If you genuinely do not know a figure, write 'not sure' and we can pull it together in a quick script."),
    ]
    for i, (k, v) in enumerate(steps):
        kv(k, v, shaded=(i % 2 == 1))
    r += 1

    section("What a strong submission looks like (what AI labs actually diligence)")
    bar_items = [
        ("Prove private provenance & age.", "Labs pay a major premium for strictly private codebases that have never been public on GitHub/npm/PyPI, especially multi-year repos with real architectural evolution (3–10+ years of commits)."),
        ("Give all-time contributor count & AI-code %.", "Current headcount hides history. Saying '34 engineers today, 154 unique human committers since 2017, ~0% AI-written pre-2023 and ~12% Copilot since' is one of the first things a lab researcher asks."),
        ("Name exact runtimes, OS, DBs & IaC.", "'Go 1.22 + Python 3.11 + React 18 on AWS EKS (Linux amd64/arm64), Postgres 15, Redis 7, Kafka, Terraform' lets a lab evaluate environment buildability immediately — 'our cloud stack' does not."),
        ("Be explicit about local bootability & tests.", "Can an engineer (or container) run `docker compose up` and execute an automated test suite offline? Codebases with working tests, migrations, and synthetic staging fixtures command dramatically higher value for RL environments."),
        ("Include the context around the code.", "Un-squashed git history, PR review threads, linked Jira/Linear bug tickets, incident postmortems, and pentest-to-patch PRs turn raw code into high-signal engineering and cybersecurity training/eval tasks."),
        ("Do not skip retired, legacy, or acquired repos.", "Retired v1 monoliths, migration branches, and acquired company codebases often hold the richest refactoring, debugging, and security-remediation histories."),
        ("Flag IP, secrets & PII friction honestly.", "Contractor IP agreements, GPL/AGPL deps, old hardcoded keys in git history, or customer PII in staging dumps are normal — flagging them upfront speeds diligence instead of stalling it."),
    ]
    for i, (k, v) in enumerate(bar_items):
        kv(k, v, shaded=(i % 2 == 1))
    r += 1

    section("Types of repositories & engineering systems to think through")
    para("Work down this checklist and ask 'do we have one of those?' Most engineering orgs have 10–25 distinct repos and systems once they include infra, tooling, security, and archived history.")
    ws.cell(row=r, column=2, value="Category")
    ws.cell(row=r, column=3, value="Examples — name whichever specific repos or products you actually use")
    _style_range(ws, 2, 3, r, fill=FILL_SUBHEADER, font=FONT_COL_HEADER, alignment=ALIGN_LEFT_MID, border=HEADER_BORDER)
    ws.row_dimensions[r].height = 24
    r += 1

    categories = [
        ("Core backend & service repos", "Monoliths, microservices, REST/GraphQL/gRPC APIs, background workers, billing/ledger engines (Go, Python, Node/TS, Java, C#, Ruby, Rust, C/C++, PHP)"),
        ("Frontend, mobile & desktop apps", "React, Next.js, Vue, Angular, Svelte, iOS (Swift/Obj-C), Android (Kotlin/Java), React Native, Flutter, Electron, native desktop"),
        ("Infrastructure-as-Code (IaC) & ops", "Terraform, Terragrunt, Pulumi, AWS CDK, CloudFormation, Ansible, Helm charts, Kubernetes YAML, Dockerfiles, Nginx/Envoy/HAProxy configs"),
        ("Source control & PR review history", "GitHub, GitLab, Bitbucket, Azure DevOps, Gerrit, Phabricator, self-hosted Git — bare repos + PR descriptions + inline code-review threads"),
        ("Issue tracking & engineering tickets", "Linear, Jira, GitHub Issues, Shortcut, YouTrack, Asana, Pivotal Tracker — bug reports, repro steps, acceptance criteria, ticket-to-PR links"),
        ("CI/CD & build systems", "GitHub Actions, GitLab CI, CircleCI, Buildkite, Jenkins, Travis, Bazel, Buck, Nix, Makefile/build scripts, release pipelines"),
        ("Automated tests & staging fixtures", "pytest, Go test, Jest/Vitest, RSpec, JUnit, Playwright, Cypress, Postman/k6 suites, anonymized/synthetic seed DB dumps, mock service harnesses"),
        ("Databases, schemas & migrations", "PostgreSQL, MySQL, MongoDB, SQL Server, Oracle, Redis, DynamoDB, Cassandra, ClickHouse, Alembic/Flyway/Liquibase/Prisma migration histories"),
        ("Data, ETL, analytics & AI/ML repos", "Airflow, Dagster, dbt, Spark, Kafka/Flink jobs, Snowflake/BigQuery SQL repos, model training/inference services, prompt/agent pipelines"),
        ("Security, pentests & bug bounties", "Annual external pentest PDFs + remediation PRs, HackerOne/Bugcrowd reports, SAST/DAST configs (Semgrep, Snyk, CodeQL), SOC 2 / HIPAA / PCI evidence"),
        ("Incident response & postmortems", "PagerDuty, Opsgenie, Incident.io, FireHydrant, Rootly — severity timelines, RCA documents, blameless postmortems, hotfix commits"),
        ("Observability, logs & telemetry", "Datadog, AWS CloudWatch, GCP Logging, Sentry, Honeycomb, New Relic, Splunk, Elastic/ELK, Prometheus/Grafana, ALB/WAF/CloudTrail logs"),
        ("Architecture docs, RFCs & runbooks", "Notion, Confluence, Google Docs, Slab, Coda, in-repo ADRs/RFCs, onboarding guides, incident runbooks, API specifications (OpenAPI/Protobuf)"),
        ("Internal engineering comms", "Slack (#eng, #incidents, #security, #architecture, #deployments), Microsoft Teams, Discord — real-time debugging and trade-off discussions"),
        ("Customer bug escalations", "Zendesk, Intercom, Front, Freshdesk, Salesforce Service — customer-reported production defects escalated to Jira/Linear and patched in Git"),
        ("Internal tools, SDKs & firmware", "Internal admin dashboards, migration scripts, developer CLIs, public/partner SDKs, embedded firmware / IoT edge code / hardware drivers"),
        ("Third-party & regulated integrations", "Stripe/Adyen/Plaid billing adapters, EHR/HL7/FHIR clinical connectors, EDI/ERP integrations, carrier/broker APIs, SSO/SAML/OAuth gateways"),
        ("Legacy, retired & acquired repos", "Retired v1 monoliths, pre-migration SVN/Mercurial/Bitbucket archives, acquired company codebases, deprecated mobile or on-prem editions"),
    ]
    for i, (cat, ex) in enumerate(categories):
        kv(cat, ex, shaded=(i % 2 == 1))

    ws.freeze_panes = "B3"


# ---------------------------------------------------------------------------
# Shared Form Schema for Tab 2 (EXAMPLE) and Tab 3 (Blank Inventory)
# ---------------------------------------------------------------------------
PROFILE_SECTIONS = [
    (
        "1. Company Information",
        [
            ("Company name", "Meridian FleetOS, Inc. (fictional)"),
            ("Website", "https://www.example-meridianfleet.com"),
            ("Country / headquarters", "United States (Austin, TX)"),
            ("Industry / vertical", "B2B Logistics, Commercial Fleet Telematics & Dispatch SaaS"),
            (
                "What the product & codebase do (2–3 sentences)",
                "Meridian builds real-time GPS telematics, automated dispatch routing, driver mobile apps, and carrier freight-settlement software for ~420 mid-market trucking and cold-chain fleets (~68,000 active trucks). Founded in 2017; acquired a regional cold-chain IoT competitor in 2021 and integrated its firmware and alerting backend into our platform.",
            ),
            ("Primary technical contact name & role", "Marcus Chen — CTO & Co-Founder (fictional)"),
            ("Contact email", "marcus.chen@example-meridianfleet.com"),
            ("Contact phone", "+1 (512) 555-0192"),
            ("Year founded", "2017"),
            ("Company operating status", "Operating"),
            ("If no longer operating: last active month / year", "N/A — actively operating"),
            ("Revenue / customer scale (approx.)", "$32M ARR; ~420 B2B fleet customers; ~68,000 connected vehicles"),
        ],
    ),
    (
        "2. Codebase Age, Scale & Provenance (Core AI Lab Diligence)",
        [
            ("How long has the codebase existed? (Oldest commit → Latest commit)", "9.7 years (2017-03 to 2026-11)"),
            (
                "Has ANY part of these repos ever been public?",
                "No — 100% private since first commit (2 tiny open-source helper libraries live in a separate public org and are excluded)",
            ),
            ("Total repositories (active + archived / retired)", "14 private repositories (11 active production/infra repos + 3 archived legacy/acquired repos)"),
            (
                "Approx. total lines of code & file count (excl. vendor / lockfiles / generated)",
                "~1.45M lines of hand-written code across ~11,800 source files (excluding node_modules, vendor, protobuf outputs)",
            ),
            (
                "Primary programming languages & frameworks (approx. % split)",
                "Go 1.22 (38% — core APIs, routing, gRPC), TypeScript/React 18/Next.js (28% — dispatch portal & driver app), Python 3.11/FastAPI/Django (20% — billing, ETL, legacy v1), Rust/C++ (7% — ELD/IoT edge), Terraform/HCL/SQL/Bash (7%)",
            ),
            ("Total git commits across all repos (approx.)", "~51,400 commits across full un-squashed history (2017-03 to 2026-11)"),
            ("Is full git history intact, or squashed / truncated?", "Full commit history intact on 12 of 14 repos; 2 frontend repos used squash-merge on GitHub since 2022 (PR commit histories still in GitHub API)"),
            ("Total merged Pull Requests / Merge Requests & review depth", "~23,800 merged PRs; ~86% have peer review approvals and inline code-review comments (avg 3.4 comments/PR)"),
            (
                "Estimated % AI-generated code (pre-2023 vs. 2023–present)",
                "0% human-only (2017–2022, ~65% of codebase); ~10–15% Copilot/Cursor autocomplete on new features (2023–2026). All PRs human-reviewed and tested.",
            ),
        ],
    ),
    (
        "3. Engineering Team Size & Historical Contributors",
        None,  # Custom 4-column table (Role | Current | Peak | All-Time Unique Contributors)
    ),
    (
        "4. Runtime, Platforms, Build & Reproducibility (Which Systems It Runs On)",
        [
            (
                "Production cloud & hosting environments",
                "AWS (us-east-1, eu-west-1 across 4 accounts: prod, staging, data, security) — EKS, RDS Aurora PostgreSQL 15, ElastiCache Redis 7, MSK Kafka, S3, CloudFront, API Gateway; Edge IoT units on embedded Linux",
            ),
            ("Operating systems & CPU architectures", "Linux (Ubuntu 22.04 & Alpine Docker containers, x86_64 + ARM64 Graviton); iOS & Android mobile clients; macOS/Linux dev workstations"),
            ("Core databases, queues & data stores", "PostgreSQL 15 + TimescaleDB (telematics time-series), Redis 7, Apache Kafka, ClickHouse (analytics), S3, DynamoDB (TF locks)"),
            (
                "Local bootability & containerization (Docker / Devcontainer / Nix)",
                "Yes — top-level docker-compose.yml boots core Go API, Python billing service, Postgres + migrations, Redis, Kafka (Redpanda), and React portal locally in ~90 seconds",
            ),
            (
                "Can it build & run offline / air-gapped once container image is built?",
                "Mostly yes — Stripe, Twilio, Samsara, and Google Maps all have local mock/sandbox adapters behind env flags; only the iOS Xcode build requires macOS",
            ),
            (
                "Automated test suite (frameworks, approx. test count, runtime & green rate)",
                "~6,400 automated tests: Go `go test` (3,100), `pytest` (1,450), Vitest/Jest (1,600), Playwright E2E (250). Full backend CI runs in 11 min (~97% green on main).",
            ),
            ("Synthetic / anonymized staging database & seed fixtures available?", "Yes — deterministic Python/SQL seed script generates 12 synthetic fleet tenants, 200 drivers, 50k GPS pings, and 4,000 invoices with zero real PII"),
            ("Infrastructure-as-Code (IaC) & CI/CD included?", "Yes — 100% of AWS infra in Terraform + Terragrunt + Helm charts; all 38 GitHub Actions CI/CD workflows included"),
        ],
    ),
    (
        "5. High-Value Engineering, Security & Incident Signals (SWE / Cyber / SRE RL)",
        [
            ("Issue tracker linked to PRs / commits?", "Yes — Linear (2022–present, ~7,800 issues) + archived Jira (2017–2022, ~6,200 issues); ~88% of merged PRs reference a ticket ID in branch or commit message"),
            ("External pentest reports, bug bounties & security fix PRs", "6 annual external pentest reports (2020–2025, Bishop Fox / Cobalt) + 41 remediated findings linked to exact git fix commits; SOC 2 Type II since 2021"),
            ("Production incident postmortems / RCAs & runbooks", "~320 structured incident postmortems in Notion + PagerDuty (2019–2026) linking alert timelines, root cause, affected services, and hotfix PRs"),
            ("Production / staging logs, APM traces & WAF telemetry", "Yes — 18 months of scrubbed CloudWatch/ALB/WAF logs, Datadog APM error traces, and Sentry crash dumps (~160 GB sampled/sanitized)"),
            (
                "Major migrations, rewrites & M&A integrations captured in git",
                "1) Django monolith -> Go microservices strangler migration (2020–2022); 2) REST v1 -> v2 + multi-tenant row-level isolation overhaul (2022); 3) 2021 acquisition of FrostTrack IoT codebase merged into platform",
            ),
        ],
    ),
    (
        "6. IP Ownership, Licensing, Scrubbing & Export Logistics",
        [
            ("IP ownership & contributor PIIAs", "100% of employees and contractors signed IP assignment (PIIA) agreements; zero client-owned or work-for-hire third-party repos"),
            ("Open-source / copyleft license flags", "Standard MIT/Apache-2.0/BSD dependencies; 1 internal PDF export worker uses an AGPL library (isolated in its own repo, flagged for review)"),
            ("Secrets, credentials & PII scrubbing requirements", "No production customer DB dumps will be shared. Automated secret scan (TruffleHog/Gitleaks) needed on 2017–2019 git history for long-rotated dev keys; Sentry/logs need email/VIN token masking."),
            ("Licensing readiness & exclusivity expectations", "Open to non-exclusive AI lab licensing (open to discussing exclusive window for right price); legal counsel reviewed standard terms"),
            ("Primary language of code, comments, tickets & docs", "English (100%)"),
            ("Approx. total export size (all repos + tickets + docs + logs)", "~185 GB total (~9 GB git bundles + GitHub/Linear JSON, ~16 GB Notion/pentest/postmortem docs, ~160 GB sanitized telemetry/logs)"),
            ("How fast could your team deliver an export?", "Core git mirrors + GitHub PRs + Linear + Terraform + seed fixtures in 1–2 weeks; scrubbed CloudWatch/Sentry telemetry in 3–4 weeks"),
            ("Can your team run exports and upload (S3 / GCS / secure transfer)?", "Yes — SRE team can run git bundle + API export scripts and upload directly to a secure bucket with minimal guidance"),
        ],
    ),
]

TEAM_EXAMPLE_ROWS = [
    ("Full-time Software Engineers (Backend, Frontend, Mobile, Data)", "34", "52 (2022 peak)", "118 unique committers"),
    ("Contractors / Agency / Fractional Engineers", "4", "14 (during 2021 IoT integration)", "29 unique committers"),
    ("DevOps / SRE / Cloud Infrastructure Engineers", "5", "7", "13 unique committers"),
    ("Security Engineers (AppSec / CloudSec)", "2", "3", "5 unique committers"),
    ("QA / SDET / Test Automation Engineers", "4", "6", "11 unique committers"),
    ("TOTAL UNIQUE HUMAN GIT CONTRIBUTORS (ALL-TIME, DEDUPLICATED)", "49 current", "76 peak", "~154 distinct engineers since 2017"),
]

TEAM_BLANK_ROWS = [
    ("Full-time Software Engineers (Backend, Frontend, Mobile, Data)", "", "", ""),
    ("Contractors / Agency / Fractional Engineers", "", "", ""),
    ("DevOps / SRE / Cloud Infrastructure Engineers", "", "", ""),
    ("Security Engineers (AppSec / CloudSec)", "", "", ""),
    ("QA / SDET / Test Automation Engineers", "", "", ""),
    ("TOTAL UNIQUE HUMAN GIT CONTRIBUTORS (ALL-TIME, DEDUPLICATED)", "", "", ""),
]

REPO_HEADERS = [
    "Repository Name",
    "Purpose / Service",
    "Languages & Frameworks",
    "Runs On (OS / Cloud / Runtime)",
    "Start Date (YYYY-MM)",
    "End Date (YYYY-MM)",
    "Years Active",
    "Approx. LOC / Files",
    "Total Commits",
    "All-Time Contributors",
    "Local Docker / Test Suite?",
    "Ever Public?",
    "Notes / Gotchas",
]

REPO_EXAMPLE_ROWS = [
    (
        "fleetos-core-api",
        "Primary multi-tenant dispatch, routing, auth & fleet API",
        "Go 1.22, Chi, gRPC, PostgreSQL 15, Redis 7",
        "AWS EKS (Alpine Linux amd64/arm64)",
        "2020-02",
        "2026-11",
        "6.8 yrs",
        "~420k LOC / 2,900 files",
        "18,400",
        "84",
        "Yes — Docker Compose + 2,100 go tests",
        "No",
        "Crown jewel repo. Multi-tenant RBAC, webhook engine, real-time dispatch state machine; 4 pentest fix PR chains.",
    ),
    (
        "fleetos-billing-settlement",
        "Freight invoicing, carrier payouts, Stripe & fuel-card ledger",
        "Python 3.11, FastAPI, SQLAlchemy, Celery, Postgres",
        "AWS EKS (Ubuntu 22.04 Linux)",
        "2019-06",
        "2026-11",
        "7.4 yrs",
        "~185k LOC / 1,350 files",
        "7,900",
        "41",
        "Yes — Docker + 980 pytest + Stripe mock",
        "No",
        "Double-entry ledger, idempotent settlement jobs, race-condition postmortems from 2022–2024.",
    ),
    (
        "fleetos-legacy-monolith (retired)",
        "Original v1 dispatch & billing monolith (replaced 2022)",
        "Python 3.8, Django 3.2, Postgres, Celery",
        "Retired AWS EC2 (Ubuntu 20.04)",
        "2017-03",
        "2022-10",
        "5.6 yrs",
        "~210k LOC / 1,700 files",
        "9,100",
        "46",
        "Partial — Dockerfile builds; ~420 pytest",
        "No",
        "Archived read-only. Great record of early startups scaling bugs & strangler migration into Go.",
    ),
    (
        "fleetos-dispatch-web",
        "Customer dispatch portal & live fleet map UI",
        "TypeScript, React 18, Next.js 14, Tailwind, GraphQL",
        "AWS CloudFront + ECS Fargate (Node 20)",
        "2018-09",
        "2026-11",
        "8.2 yrs",
        "~240k LOC / 2,400 files",
        "8,600",
        "52",
        "Yes — Node 20 + 1,300 Vitest + Playwright",
        "No",
        "Squash-merged since 2022 (full PR history in GitHub export). Contains rich role-gated UI flows.",
    ),
    (
        "fleetos-driver-mobile",
        "iOS & Android driver ELD compliance, POD scan & route app",
        "TypeScript, React Native, Swift/Kotlin native modules",
        "iOS 15+ / Android 11+ (offline-first SQLite)",
        "2019-01",
        "2026-11",
        "7.9 yrs",
        "~135k LOC / 1,150 files",
        "4,200",
        "24",
        "Partial — Jest unit tests on Linux; iOS build needs macOS",
        "No",
        "Complex offline-sync conflict resolution & Bluetooth ELD hardware protocol.",
    ),
    (
        "terraform-meridian-aws",
        "Multi-account AWS infrastructure-as-code & K8s Helm charts",
        "Terraform 1.7, Terragrunt, HCL, Helm, K8s YAML",
        "AWS (4 accounts: prod, staging, data, security)",
        "2018-04",
        "2026-11",
        "8.6 yrs",
        "~48k LOC / 620 files",
        "3,800",
        "27",
        "Yes — terraform validate / tflint / checkov offline",
        "No",
        "Full VPC, EKS, IAM, OIDC, KMS, RDS, WAF, and SOC 2 hardening commits over 8+ years.",
    ),
    (
        "telematics-ingest-pipeline",
        "High-throughput GPS/CAN-bus stream processor & alerting",
        "Go 1.22, Kafka, TimescaleDB, ClickHouse, dbt",
        "AWS EKS (ARM64 Graviton Linux)",
        "2020-08",
        "2026-11",
        "6.3 yrs",
        "~95k LOC / 680 files",
        "3,400",
        "29",
        "Yes — Docker + replayable fixture stream",
        "No",
        "Processes 18k events/sec; rich concurrency, backpressure, and schema-evolution commits.",
    ),
    (
        "frosttrack-iot-edge (acquired 2021)",
        "Cold-chain temperature sensor gateway firmware & sync agent",
        "Rust, C++17, MQTT, SQLite",
        "Embedded Linux ARM64 (Yocto / Raspberry Pi CM4)",
        "2018-11",
        "2026-11",
        "8.0 yrs",
        "~62k LOC / 490 files",
        "2,100",
        "14",
        "Yes — cargo test + Linux simulator binary",
        "No",
        "Acquired competitor repo integrated in 2021; includes OTA firmware signing & TLS pinning fixes.",
    ),
    (
        "fleetos-internal-cli-and-ops",
        "Internal tenant provisioning, DB migration & incident scripts",
        "Python 3.11, Go, Bash, SQL",
        "Linux / macOS ops workstations & AWS Bastion",
        "2018-06",
        "2026-11",
        "8.5 yrs",
        "~28k LOC / 310 files",
        "1,450",
        "38",
        "Yes — pytest + mock AWS/Postgres harness",
        "No",
        "Includes the deterministic synthetic staging-DB seed generator.",
    ),
    (
        "fleetos-pdf-compliance-worker",
        "BOL / DOT inspection PDF generation & e-sign webhook service",
        "Python 3.11, FastAPI, WeasyPrint",
        "AWS ECS Fargate (Linux amd64)",
        "2021-03",
        "2026-11",
        "5.7 yrs",
        "~24k LOC / 210 files",
        "950",
        "12",
        "Yes — Docker + pytest",
        "No",
        "Flag: uses 1 AGPL PDF dependency — isolated here so it can be easily excluded if needed.",
    ),
]

SYSTEM_HEADERS = [
    "System / Tool",
    "Category / What You Use It For",
    "Approx. Export Size",
    "Years of Data",
    "Start Date (YYYY-MM)",
    "End Date (YYYY-MM)",
    "What's Inside (counts & concrete examples)",
    "Can It Export?",
    "Notes / Restrictions",
]

SYSTEM_EXAMPLE_ROWS = [
    (
        "GitHub Enterprise Cloud",
        "Source control, PRs, inline code reviews & Actions CI",
        "~8.2 GB (git mirrors + JSON)",
        "9.7 yrs",
        "2017-03",
        "2026-11",
        "14 private repos, ~51,400 commits, ~23,800 merged PRs with ~81,000 inline review comments, 38 CI workflow definitions",
        "Yes — git mirror + GraphQL/REST API",
        "2017–2019 commit history should pass through TruffleHog/Gitleaks secret scrub before transfer.",
    ),
    (
        "Linear (2022–present)",
        "Engineering issue tracking & bug triage",
        "~420 MB JSON",
        "4.8 yrs",
        "2022-02",
        "2026-11",
        "~7,800 issues (bugs, feature specs, security tasks, repro steps, stack traces), 88% linked to GitHub PR IDs",
        "Yes — GraphQL API / CSV",
        "Cleanest bug-description-to-fix-PR pairing in the company.",
    ),
    (
        "Jira Cloud (retired 2022)",
        "Legacy engineering issue tracking",
        "~680 MB JSON/XML",
        "5.0 yrs",
        "2017-03",
        "2022-02",
        "~6,200 early-stage tickets, monolith refactor epics, customer bug escalations",
        "Yes — archived backup zip",
        "Read-only archive sitting in S3; still maps cleanly to commit prefixes (MER-xxxx).",
    ),
    (
        "Notion",
        "Architecture docs, ADRs, RFCs, runbooks & postmortems",
        "~3.8 GB Markdown/PDF",
        "7.5 yrs",
        "2019-05",
        "2026-11",
        "~140 architecture RFCs/ADRs, ~320 incident postmortems (RCAs), ~95 SRE runbooks, onboarding guides",
        "Yes — Workspace Markdown + API",
        "Customer names occasionally appear in early postmortems — straightforward regex/NER mask.",
    ),
    (
        "External Pentests & Bug Bounty (Bishop Fox / Cobalt)",
        "Security assessments & remediation tracking",
        "~1.2 GB PDFs + CSV",
        "6.0 yrs",
        "2020-06",
        "2026-06",
        "6 annual web/API/cloud pentest reports, 41 verified High/Med/Low findings with PoCs linked to exact remediation PRs",
        "Yes — Drive PDFs + Linear links",
        "Goldmine for realistic cybersecurity eval/training tasks; vendor names can be redacted.",
    ),
    (
        "AWS CloudWatch + ALB + WAF + CloudTrail Logs",
        "Production infrastructure & security telemetry",
        "~110 GB (sampled 18 mo)",
        "1.5 yrs (retained)",
        "2025-05",
        "2026-11",
        "Structured JSON app logs, ALB request/latency logs, WAF block events, CloudTrail IAM audit trails",
        "Yes — S3 export (gzipped JSONL)",
        "Needs IP/JWT/auth-header scrubbing script (already used for staging replay).",
    ),
    (
        "Datadog APM & Error Tracking",
        "Distributed traces, latency spikes & alerts",
        "~35 GB (archived exports)",
        "3.0 yrs",
        "2023-11",
        "2026-11",
        "Service dependency maps, slow-query traces, alert monitor configs (Terraform-managed), incident snapshots",
        "Partial — API export for snapshots/monitors",
        "Raw live traces expire after 30 days; incident trace snapshots archived in S3.",
    ),
    (
        "Sentry",
        "Application crash reports & stack traces",
        "~15 GB JSON",
        "5.0 yrs",
        "2021-11",
        "2026-11",
        "~190,000 grouped backend/frontend exceptions with full stack frames, release SHAs, and resolved-by commit links",
        "Yes — REST API",
        "PII scrubber already enabled in Sentry; double-check request body fields.",
    ),
    (
        "PagerDuty",
        "On-call incident timelines & escalations",
        "~250 MB JSON",
        "6.5 yrs",
        "2020-05",
        "2026-11",
        "~1,850 triggered incidents, responder timelines, escalation paths, linked to Notion RCA docs",
        "Yes — REST API",
        "Clean pairing with Datadog alerts + GitHub hotfix PRs.",
    ),
    (
        "Slack (Engineering & Incident Channels Only)",
        "Real-time debugging, war-rooms & design trade-offs",
        "~6.5 GB JSON",
        "6.0 yrs",
        "2020-11",
        "2026-11",
        "Export of ~28 public eng channels (#eng-backend, #incidents, #security, #architecture, #deploys); excludes HR/DMs",
        "Yes — Enterprise/Admin export",
        "Only public engineering channels; requires user-name pseudonymization.",
    ),
    (
        "Zendesk (Escalated Technical Bugs)",
        "Customer-reported defects linked to engineering",
        "~1.4 GB JSON",
        "6.0 yrs",
        "2020-11",
        "2026-11",
        "~4,900 L2/L3 escalated technical tickets with customer reproduction notes linked to Linear issue IDs",
        "Yes — API export",
        "Customer emails/company names require PII redaction.",
    ),
    (
        "PostgreSQL / ClickHouse Schemas & Seed Fixtures",
        "Database schema evolution & synthetic test data",
        "~4.5 GB SQL/Parquet",
        "9.7 yrs",
        "2017-03",
        "2026-11",
        "~680 sequential schema migrations + deterministic synthetic staging DB seed (12 tenants, zero real customer data)",
        "Yes — in-repo + S3 fixture bundle",
        "Zero real customer PII — built specifically for CI and local dev bootability.",
    ),
]

EXAMPLE_NARRATIVE = (
    "Our codebase is nearly ten years of real B2B infrastructure software built by ~154 different human engineers across Go, Python, "
    "TypeScript, Rust, and Terraform — and none of it has ever been public. The highest-signal material is not just the current `main` "
    "branch, it is the full causal chain connecting what broke in production to how senior engineers fixed it: 23,800 merged PRs with "
    "inline review debates, 14,000 Linear/Jira tickets (~88% linked directly to PRs), 320 blameless incident postmortems, and 6 years "
    "of external pentest reports mapped commit-for-commit to our security patches.\n\n"
    "Three bodies of engineering history run especially deep. First, large-scale migrations: the repo captures our entire 2020–2022 "
    "strangler migration off a Django monolith into Go microservices, plus the 2021 integration of an acquired Rust/C++ IoT competitor "
    "(FrostTrack) with a totally different data model and auth scheme. Second, gnarly correctness & concurrency bugs: our double-entry "
    "freight-settlement ledger and 18k-msg/sec telematics pipeline have dozens of real race conditions, idempotency bugs, and deadlock "
    "fixes with accompanying regression tests. Third, end-to-end reproducibility: unlike many legacy apps, our core stack boots locally "
    "via Docker Compose in ~90 seconds against a synthetic multi-tenant seed DB with ~6,400 automated tests.\n\n"
    "The constraints are concrete and manageable. Production customer databases are strictly excluded (we provide full schemas, migrations, "
    "and synthetic fixtures instead). Git commits from 2017–2019 need an automated secret scan for long-rotated dev keys before transfer, "
    "Slack/Notion/Zendesk exports need standard PII redaction (customer emails, names, VINs), and one small isolated PDF microservice "
    "uses an AGPL dependency that can be excluded cleanly if needed. Every employee and contractor signed IP assignment agreements."
)

BLANK_NARRATIVE_PROMPT = (
    "[Free text — 2 to 4 paragraphs is plenty]\n\n"
    "What would a senior engineer or AI lab learn from your codebase and engineering history? Think beyond the current snapshot of `main`: "
    "what were your hardest production outages, security incidents, or multi-quarter migrations? Where is your domain logic most complex or "
    "subtle (billing, concurrency, multi-tenancy, hardware/protocols, legacy rewrites)? How cleanly do tickets, PR reviews, tests, and "
    "postmortems connect — and what IP, PII, secret-scrubbing, or third-party constraints should we flag early?"
)


def build_inventory_tab(wb: openpyxl.Workbook, *, is_example: bool) -> None:
    title_tab = "EXAMPLE - Filled Out" if is_example else "Inventory_COMPANYNAME"
    ws = wb.create_sheet(title=title_tab)
    ws.views.sheetView[0].showGridLines = True

    # 13 columns so Table A fits cleanly without horizontal squishing
    col_widths = {
        1: 36,  # Label / Repo Name / System Name
        2: 28,  # Value start / Purpose
        3: 24,  # Languages / Size
        4: 24,  # Runs On / Years
        5: 14,  # Start Date
        6: 14,  # End Date
        7: 13,  # Years Active / What's Inside start
        8: 20,  # LOC / Files
        9: 14,  # Commits
        10: 15, # All-Time Contributors
        11: 24, # Local Docker / Tests
        12: 12, # Ever Public?
        13: 34, # Notes / Gotchas
    }
    for col_idx, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    max_col = 13
    banner_title = (
        "Company Codebase & Engineering Data Inventory — EXAMPLE"
        if is_example
        else "Company Codebase & Engineering Data Inventory"
    )
    banner_sub = (
        "ILLUSTRATIVE EXAMPLE ONLY — fictional company (Meridian FleetOS, Inc.) and dummy data. Use this tab as the standard for a complete, lab-ready submission."
        if is_example
        else "Complete the shaded fields. Rough estimates are fine throughout. Read the 'Read Me' tab first and use 'EXAMPLE - Filled Out' as your yardstick."
    )
    r = _add_title_banner(ws, max_col, banner_title, banner_sub, is_example=is_example)

    val_fill = FILL_WHITE if is_example else FILL_INPUT
    dv_yes_no_partial = DataValidation(type="list", formula1='"Yes,Partial,No,Not sure"', allow_blank=True)
    dv_ever_public = DataValidation(type="list", formula1='"No - Never Public,Partially Public,Yes - Was Public,Not sure"', allow_blank=True)
    dv_status = DataValidation(type="list", formula1='"Operating,Acquired / Merged,Wound Down / Archived,Paused"', allow_blank=True)
    if not is_example:
        ws.add_data_validation(dv_yes_no_partial)
        ws.add_data_validation(dv_ever_public)
        ws.add_data_validation(dv_status)

    # Render Sections 1..6
    for sec_title, rows in PROFILE_SECTIONS:
        r = _add_section_header(ws, r, max_col, sec_title)
        if rows is None:
            # Section 3: Team Size & Historical Contributors (Current | Peak | All-Time Unique Contributors)
            ws.cell(row=r, column=1, value="Engineering Role / Group")
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
            ws.cell(row=r, column=2, value="Current Headcount")
            ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
            ws.cell(row=r, column=4, value="Peak Headcount (and Year)")
            ws.merge_cells(start_row=r, start_column=7, end_row=r, end_column=13)
            ws.cell(row=r, column=7, value="All-Time Unique Contributors Who Have Worked on / Committed to the Codebase")
            _style_range(ws, 1, max_col, r, fill=FILL_SUBHEADER, font=FONT_COL_HEADER, alignment=ALIGN_LEFT_MID, border=HEADER_BORDER)
            ws.row_dimensions[r].height = 24
            r += 1

            team_rows = TEAM_EXAMPLE_ROWS if is_example else TEAM_BLANK_ROWS
            for idx, (role, cur, peak, alltime) in enumerate(team_rows):
                is_total = idx == len(team_rows) - 1
                ws.cell(row=r, column=1, value=role)
                ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
                ws.cell(row=r, column=2, value=cur)
                ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
                ws.cell(row=r, column=4, value=peak)
                ws.merge_cells(start_row=r, start_column=7, end_row=r, end_column=13)
                ws.cell(row=r, column=7, value=alltime)

                lbl_fill = FILL_SUBHEADER if is_total else FILL_ZEBRA
                v_fill = FILL_SUBHEADER if (is_total and is_example) else val_fill
                lbl_font = FONT_COL_HEADER if is_total else FONT_LABEL
                v_font = FONT_LABEL if is_total else FONT_BODY
                _style_range(ws, 1, 1, r, fill=lbl_fill, font=lbl_font, alignment=ALIGN_LEFT_MID, border=BOX_BORDER)
                _style_range(ws, 2, max_col, r, fill=v_fill, font=v_font, alignment=ALIGN_LEFT_MID, border=BOX_BORDER)
                ws.row_dimensions[r].height = 24
                r += 1

            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=max_col)
            ws.cell(
                row=r,
                column=1,
                value="Tip: All-time unique committers can be checked quickly with `git shortlog -sn --all | wc -l`. Enter 0 where none.",
            )
            _style_range(ws, 1, max_col, r, font=FONT_HINT, alignment=ALIGN_LEFT_MID)
            ws.row_dimensions[r].height = 20
            r += 2
            continue

        for label, example_val in rows:
            ws.cell(row=r, column=1, value=label)
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=max_col)
            val = example_val if is_example else ""
            ws.cell(row=r, column=2, value=val)
            _style_range(ws, 1, 1, r, fill=FILL_ZEBRA, font=FONT_LABEL, alignment=ALIGN_LEFT, border=BOX_BORDER)
            _style_range(ws, 2, max_col, r, fill=val_fill, font=FONT_BODY, alignment=ALIGN_LEFT, border=BOX_BORDER)

            if not is_example:
                if "operating status" in label.lower():
                    dv_status.add(f"B{r}")
                elif "ever been public" in label.lower():
                    dv_ever_public.add(f"B{r}")
                elif any(k in label.lower() for k in ("local bootability", "run offline", "seed fixtures", "iac", "can your team")):
                    dv_yes_no_partial.add(f"B{r}")

            merged_w = sum(col_widths[c] for c in range(2, max_col + 1))
            ws.row_dimensions[r].height = _estimate_row_height(
                [(label, col_widths[1]), (val, merged_w)], min_h=24 if not is_example else 22
            )
            r += 1
        r += 1

    # -----------------------------------------------------------------------
    # TABLE A: Repositories Inventory (one row per repo)
    # -----------------------------------------------------------------------
    r = _add_section_header(
        ws,
        r,
        max_col,
        "7. Table A — Code Repositories Inventory (one row per repository — include active, infra/IaC, frontend, mobile, data & retired/acquired repos)",
    )
    for c_idx, h in enumerate(REPO_HEADERS, start=1):
        ws.cell(row=r, column=c_idx, value=h)
    _style_range(ws, 1, max_col, r, fill=FILL_SUBHEADER, font=FONT_COL_HEADER, alignment=ALIGN_CENTER, border=HEADER_BORDER)
    ws.row_dimensions[r].height = 32
    r += 1

    if is_example:
        for i, row_vals in enumerate(REPO_EXAMPLE_ROWS):
            fill = FILL_ZEBRA if i % 2 == 1 else FILL_WHITE
            for c_idx, val in enumerate(row_vals, start=1):
                ws.cell(row=r, column=c_idx, value=val)
            _style_range(ws, 1, max_col, r, fill=fill, font=FONT_BODY, alignment=ALIGN_LEFT, border=BOX_BORDER)
            ws.cell(row=r, column=1).font = FONT_LABEL
            ws.row_dimensions[r].height = _estimate_row_height(
                [(row_vals[c], col_widths[c + 1]) for c in range(len(row_vals))], min_h=28
            )
            r += 1
    else:
        # 1 helper EXAMPLE row + 15 blank shaded rows
        ex_row = (
            "EXAMPLE: core-billing-api",
            "Multi-tenant billing & payments API",
            "Go 1.22, Postgres 15, Redis",
            "AWS EKS (Linux amd64)",
            "2019-04",
            "2026-11",
            "7.6 yrs",
            "~180k LOC / 1,200 files",
            "7,400",
            "38",
            "Yes — Docker + 900 tests",
            "No - Never Public",
            "Full git history; 3 external pentest fix PRs",
        )
        for c_idx, val in enumerate(ex_row, start=1):
            ws.cell(row=r, column=c_idx, value=val)
        _style_range(ws, 1, max_col, r, fill=FILL_EXAMPLE_NOTE, font=FONT_HINT, alignment=ALIGN_LEFT, border=BOX_BORDER)
        ws.row_dimensions[r].height = 30
        r += 1

        for _ in range(15):
            _style_range(ws, 1, max_col, r, fill=FILL_INPUT, font=FONT_BODY, alignment=ALIGN_LEFT, border=BOX_BORDER)
            dv_ever_public.add(f"L{r}")
            ws.row_dimensions[r].height = 26
            r += 1

    r += 1

    # -----------------------------------------------------------------------
    # TABLE B: Surrounding Engineering, Infra, Security & Telemetry Systems
    # -----------------------------------------------------------------------
    r = _add_section_header(
        ws,
        r,
        max_col,
        "8. Table B — Surrounding Engineering, Infra, Security & Telemetry Systems (one row per tool — PRs, tickets, CI, logs, postmortems, pentests, docs)",
    )
    # Map 9 logical columns cleanly across the 13 grid columns:
    # 1: System/Tool | 2-3: Category | 4: Size | 5: Start | 6: End | 7: Years | 8-10: What's Inside | 11: Can Export | 12-13: Notes
    sys_spans = [
        (1, 1, "System / Tool"),
        (2, 3, "Category / What You Use It For"),
        (4, 4, "Approx. Export Size (GB/TB)"),
        (5, 5, "Start Date (YYYY-MM)"),
        (6, 6, "End Date (YYYY-MM)"),
        (7, 7, "Years of Data"),
        (8, 10, "What's Inside (counts & concrete examples)"),
        (11, 11, "Can It Export?"),
        (12, 13, "Notes / Restrictions"),
    ]
    for c1, c2, hdr in sys_spans:
        if c2 > c1:
            ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
        ws.cell(row=r, column=c1, value=hdr)
    _style_range(ws, 1, max_col, r, fill=FILL_SUBHEADER, font=FONT_COL_HEADER, alignment=ALIGN_CENTER, border=HEADER_BORDER)
    ws.row_dimensions[r].height = 32
    r += 1

    def write_sys_row(vals_9: tuple[str, ...], fill, font, *, first_bold: bool = False, add_dv: bool = False):
        nonlocal r
        # Reorder tuple from SYSTEM_EXAMPLE_ROWS: (sys, cat, size, yrs, start, end, inside, export, notes)
        # -> spans order: (sys, cat, size, start, end, yrs, inside, export, notes)
        ordered = (vals_9[0], vals_9[1], vals_9[2], vals_9[4], vals_9[5], vals_9[3], vals_9[6], vals_9[7], vals_9[8])
        widths_for_h = []
        for (c1, c2, _), v in zip(sys_spans, ordered):
            if c2 > c1:
                ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
            ws.cell(row=r, column=c1, value=v)
            widths_for_h.append((v, sum(col_widths[c] for c in range(c1, c2 + 1))))
        _style_range(ws, 1, max_col, r, fill=fill, font=font, alignment=ALIGN_LEFT, border=BOX_BORDER)
        if first_bold:
            ws.cell(row=r, column=1).font = FONT_LABEL
        if add_dv:
            dv_yes_no_partial.add(f"K{r}")
        ws.row_dimensions[r].height = _estimate_row_height(widths_for_h, min_h=28)
        r += 1

    if is_example:
        for i, srow in enumerate(SYSTEM_EXAMPLE_ROWS):
            write_sys_row(srow, FILL_ZEBRA if i % 2 == 1 else FILL_WHITE, FONT_BODY, first_bold=True)
    else:
        ex_sys = (
            "EXAMPLE: GitHub Enterprise",
            "Source control, PRs, inline reviews & CI",
            "~8 GB",
            "7 yrs",
            "2019-04",
            "2026-11",
            "12 repos, 22k commits, 9,400 merged PRs with inline review comments",
            "Yes - API / git mirror",
            "Needs automated secret scan on 2019–2020 commits",
        )
        write_sys_row(ex_sys, FILL_EXAMPLE_NOTE, FONT_HINT)
        for _ in range(18):
            write_sys_row(("", "", "", "", "", "", "", "", ""), FILL_INPUT, FONT_BODY, add_dv=True)

    r += 1

    # -----------------------------------------------------------------------
    # SECTION 9: Free-Text Narrative
    # -----------------------------------------------------------------------
    r = _add_section_header(ws, r, max_col, "9. What would a senior engineer or AI lab learn from your codebase & history?")
    ws.merge_cells(start_row=r, start_column=1, end_row=r + 6, end_column=max_col)
    narrative_text = EXAMPLE_NARRATIVE if is_example else BLANK_NARRATIVE_PROMPT
    ws.cell(row=r, column=1, value=narrative_text)
    for rr in range(r, r + 7):
        _style_range(
            ws,
            1,
            max_col,
            rr,
            fill=(FILL_WHITE if is_example else FILL_INPUT),
            font=(FONT_BODY if is_example else FONT_HINT),
            alignment=ALIGN_LEFT,
            border=BOX_BORDER,
        )
        ws.row_dimensions[rr].height = 28 if is_example else 24

    ws.freeze_panes = "B3"


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    build_readme_tab(wb)
    build_inventory_tab(wb, is_example=True)
    build_inventory_tab(wb, is_example=False)
    wb.save(OUT_PATH)
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes) with tabs: {wb.sheetnames}")


if __name__ == "__main__":
    main()
