#!/usr/bin/env python3
"""
Exhaustive Exa Benchmark & RL-Environment Discovery Crawler.
Uses all three Exa API endpoints:
  1. /search       (32 targeted category, vertical, and directory queries)
  2. /contents     (deep methodology extraction from master directories & primary papers)
  3. /findSimilar  (long-tail discovery from 12 seed benchmark URLs)

Reads EXA_API_KEY from environment or repo .env file.
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE_URL = "https://api.exa.ai"

def load_api_key() -> str:
    key = os.environ.get("EXA_API_KEY", "").strip()
    if key:
        return key
    for candidate in [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[3] / ".env",
    ]:
        if candidate.exists():
            for line in candidate.read_text().splitlines():
                line = line.strip()
                if line.startswith("EXA_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("EXA_API_KEY not found in environment or .env")

def post_exa(endpoint: str, payload: dict, api_key: str, timeout: int = 45):
    req = urllib.request.Request(
        f"{BASE_URL}{endpoint}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "User-Agent": "benchmark-second-brain/2.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

# 1. Exhaustive category + vertical + directory search queries
SEARCH_QUERIES = [
    # SWE & Coding
    ("swe_frontier", "FrontierSWE OR DeepSWE OR sudo L7 OR SWE-bench Pro V2 OR FeatureBench coding agent benchmark 2026"),
    ("swe_live_multi", "SWE-bench-Live OR SWE-rebench OR Multi-SWE-bench OR Commit0 OR SWE-Gym OR APEX-SWE benchmark"),
    ("code_qa_refactor", "SWE Atlas OR BigCodeBench OR LiveCodeBench OR Aider Polyglot OR Vibe Code Bench OR VeriBench"),
    # Terminal, DevOps, Security, Cyber
    ("terminal_devops", "Terminal-Bench 2.0 OR Terminal-Bench 4.0 OR Harbor Index OR SRE-Bench OR DevOps agent benchmark"),
    ("cyber_security", "CyberGym OR CyberGym-Verified OR Cybench OR BountyBench OR EVMbench OR CVE-Bench OR SecBench"),
    # AI R&D & Science
    ("ai_rd_rsi", "RSI Bench OR MLE-Bench OR RE-Bench OR PaperBench OR AutoResearchExam OR MLAgentBench OR CORE-Bench"),
    ("science_bio_phys", "DrugDiscoveryBench OR Terminal-Bench Science OR ScienceAgentBench OR FrontierPhysics OR Lab-Bench OR BixBench OR VIALS"),
    # Finance, Accounting, Tax, PE, Consulting
    ("finance_pe_ib", "Westworld Finance Diligence Bench OR DealTrace Bench OR Vals Finance Agent v2 OR Tax Agent Bench OR APEX-Accounting"),
    ("spreadsheets_fin", "SpreadsheetBench 2 OR FINCH finance benchmark OR FinBen OR FinanceBench OR DAYJOB finance"),
    # Legal & Compliance
    ("legal_benchmarks", "Harvey LAB OR RedlineBench OR Legal Research Bench Vals OR CorpLaw Idler OR BigLaw Bench OR DAYJOB law OR LegalBench"),
    # Healthcare & Medicine
    ("healthcare_med", "HealthBench Professional OR DAYJOB healthcare OR RealmPathology micro1 OR MedBench OR clinical agent benchmark 2026"),
    # Enterprise Workplace, E-commerce, CRM, Multi-Agent
    ("workplace_worlds", "APEX-Agents 1.1 OR Cooperation Bench Scale OR TheAgentCompany OR WorkArena OR OfficeBench OR CRMArena-Pro"),
    ("real_company_twins", "Idler ShelfLife OR Plato simulated workplaces OR Fleet AI enterprise replicas OR Toloka Arena pass^5"),
    ("economic_labor", "OpenAI GDPval OR Remote Labor Index RLI OR SWE-Lancer OR Vending-Bench 2 OR Tuesday@Work Index"),
    # Computer Use, Browser & Mobile GUI
    ("computer_use_os", "OSWorld 2.0 OR Cua-Bench OR AndroidWorld OR ScreenSpot-Pro OR Coarena Computer Use Arena"),
    ("browser_agents", "WebBench Halluminate OR BrowserBench OR Westworld v1 OR ClawBench OR Online-Mind2Web OR Odysseys2 OR LiveBench Browser"),
    # Tool Use, MCP, Voice, Multi-Turn
    ("tool_use_mcp", "MCP-Atlas OR tau2-bench OR tau2-bench-verified OR BFCL v3 v4 OR AppWorld OR Gaia2"),
    ("voice_multiturn", "AudioMultiChallenge OR MultiChallenge OR Multi-IF OR HiL-Bench OR voice agent benchmark 2026"),
    # Deep Research & Knowledge
    ("deep_research", "BrowseComp OR ResearchRubrics OR DeepResearch Bench II OR SimpleQA OR SealQA OR FRAMES benchmark"),
    # Frontier Reasoning, Math & Abstract
    ("frontier_reasoning", "Humanity's Last Exam Diamond OR ARC-AGI-2 OR ARC-AGI-3 OR FrontierMath OR WitnessBench OR EnigmaEval OR Humanity's Sixth Sense"),
    ("general_evals", "LiveBench OR Reasoning Gym OR SciCode OR PolyMath OR Artificial Analysis Intelligence Index 2026"),
    # Safety, QA, Reward Hacking & Meta-Benchmarks
    ("qa_reward_hacking", "Custodes Halluminate QA benchmark OR BenchGuard OR Auto Benchmark Audit OR CHERRL OR RubricArmor OR Hack-Verifiable"),
    ("safety_alignment", "Fortress Scale OR DistressBench OR CAREBench Handshake OR AgentDojo OR HarmBench benchmark 2026"),
    # RL Env Platforms, Marketplaces & Startups
    ("rl_platforms", "HUD RL environments OR Bespoke Labs OR Patronus AI RL OR BenchFlow SkillsBench ClawsBench OR Collinear AI OR Veris AI"),
    ("rl_gyms_formats", "Harbor framework OR Prime Intellect Verifiers v1 OR NVIDIA NeMo Gym OR OpenEnv OR Inspect AI OR AgentEnv OR Archipelago"),
    ("game_embodied_other", "Good Start Labs OR Dual-Arm Sim micro1 OR MissionReport OR Robo Use OR GenesisBench OR AA-3D"),
    # Master Directories & Aggregators
    ("dir_rl_vendors", "site:rl-list.com OR site:rlresearch.ai/vendors OR site:humandepth.org/resources/rl-environment-companies"),
    ("dir_benchmarks", "site:benchmarkalmanac.com/benchmarks OR site:hub.harborframework.com/orgs"),
]

# 2. High-value pages to extract full methodology text from
CONTENT_URLS = [
    # Master directories
    "https://www.rl-list.com/",
    "https://humandepth.org/resources/rl-environment-companies/",
    "https://pavlovslist.com/",
    "https://toprlenvironments.com/",
    # Halluminate deep dives
    "https://www.halluminate.ai/blog/due-diligence-bench",
    "https://www.halluminate.ai/blog/dealtrace",
    "https://www.halluminate.ai/blog/qa-benchmark",
    # Startup benchmarks we just discovered
    "https://idler.ai/",
    "https://www.proximal.ai/",
    "https://www.benchflow.ai/",
    "https://toloka.ai/blog/toloka-arena-independent-evaluation-of-agentic-intelligence/",
    "https://claw-bench.com/leaderboard",
    # Key 2026 papers & methodologies
    "https://arxiv.org/html/2610.01306",     # Surge DAYJOB
    "https://arxiv.org/html/2611.30517v3",   # Surge sudo L7
    "https://arxiv.org/html/2602.10975",     # FeatureBench
    "https://arxiv.org/html/2602.11964",     # Meta Gaia2
    "https://arxiv.org/html/2610.24206v1",   # SWE-Bench Pro V2
    "https://osworld-v2.xlang.ai/",          # OSWorld 2.0
    "https://labs.scale.com/blog/cooperation-bench", # Scale Cooperation Bench
    "https://labs.scale.com/leaderboard/rsi-bench",  # Scale RSI Bench
]

# 3. Seed URLs for Exa /findSimilar to catch long-tail benchmarks we didn't name
SIMILAR_SEEDS = [
    ("sim_deepswe", "https://deepswe.datacurve.ai/blog/deepswe"),
    ("sim_mercor", "https://www.mercor.com/apex/methodology/"),
    ("sim_halluminate", "https://www.halluminate.ai/blog/due-diligence-bench"),
    ("sim_dayjob", "https://arxiv.org/html/2610.01306"),
    ("sim_coop", "https://labs.scale.com/blog/cooperation-bench"),
    ("sim_idler", "https://idler.ai/"),
    ("sim_toloka", "https://toloka.ai/arena"),
    ("sim_harbor", "https://hub.harborframework.com/orgs/terminal-bench/datasets/terminal-bench-2"),
]

def main():
    api_key = load_api_key()
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("workspace/benchmark_second_brain/raw_exa")
    out_dir.mkdir(parents=True, exist_ok=True)

    search_out = {}
    errors = {}

    def do_search(tag, q):
        try:
            res = post_exa("/search", {
                "query": q,
                "type": "auto",
                "numResults": 10,
                "contents": {
                    "text": {"maxCharacters": 2500},
                    "highlights": {"numSentences": 3, "highlightsPerUrl": 2},
                }
            }, api_key)
            return tag, res.get("results", []), None
        except Exception as e:
            return tag, [], str(e)

    print(f"Running {len(SEARCH_QUERIES)} Exa /search queries...")
    with ThreadPoolExecutor(max_workers=6) as ex:
        for fut in as_completed([ex.submit(do_search, t, q) for t, q in SEARCH_QUERIES]):
            t, res, err = fut.result()
            if err:
                errors[f"search:{t}"] = err
                print(f"  [ERR] search:{t}: {err}", file=sys.stderr)
            else:
                search_out[t] = res
                print(f"  [OK] search:{t}: {len(res)}")

    # Fetch contents in two batches of 10
    contents_out = []
    print(f"Fetching {len(CONTENT_URLS)} URLs via Exa /contents...")
    for i in range(0, len(CONTENT_URLS), 10):
        batch = CONTENT_URLS[i:i+10]
        try:
            res = post_exa("/contents", {
                "ids": batch,
                "text": {"maxCharacters": 8000}
            }, api_key, timeout=60)
            contents_out.extend(res.get("results", []))
            print(f"  [OK] contents batch {i//10+1}: {len(res.get('results', []))}")
        except Exception as e:
            errors[f"contents:{i//10+1}"] = str(e)
            print(f"  [ERR] contents batch {i//10+1}: {e}", file=sys.stderr)

    # Run /findSimilar for long-tail discovery
    similar_out = {}
    def do_similar(tag, url):
        try:
            res = post_exa("/findSimilar", {
                "url": url,
                "numResults": 8,
                "excludeSourceDomain": True,
                "contents": {
                    "highlights": {"numSentences": 3, "highlightsPerUrl": 2}
                }
            }, api_key)
            return tag, res.get("results", []), None
        except Exception as e:
            return tag, [], str(e)

    print(f"Running {len(SIMILAR_SEEDS)} Exa /findSimilar long-tail queries...")
    with ThreadPoolExecutor(max_workers=4) as ex:
        for fut in as_completed([ex.submit(do_similar, t, u) for t, u in SIMILAR_SEEDS]):
            t, res, err = fut.result()
            if err:
                errors[f"similar:{t}"] = err
                print(f"  [ERR] similar:{t}: {err}", file=sys.stderr)
            else:
                similar_out[t] = res
                print(f"  [OK] similar:{t}: {len(res)}")

    # Deduplicate all unique URLs discovered
    seen = {}
    def add_item(src, it):
        url = it.get("url")
        if not url:
            return
        if url not in seen:
            seen[url] = {
                "url": url,
                "title": it.get("title", ""),
                "publishedDate": (it.get("publishedDate") or "")[:10],
                "sources": [src],
                "highlights": it.get("highlights") or [],
                "text": it.get("text") or "",
            }
        else:
            seen[url]["sources"].append(src)
            if len(it.get("text") or "") > len(seen[url]["text"]):
                seen[url]["text"] = it.get("text") or ""

    for t, items in search_out.items():
        for it in items:
            add_item(f"search:{t}", it)
    for it in contents_out:
        add_item("contents", it)
    for t, items in similar_out.items():
        for it in items:
            add_item(f"similar:{t}", it)

    (out_dir / "search_raw.json").write_text(json.dumps(search_out, indent=2))
    (out_dir / "contents_raw.json").write_text(json.dumps(contents_out, indent=2))
    (out_dir / "similar_raw.json").write_text(json.dumps(similar_out, indent=2))
    (out_dir / "corpus_dedup.json").write_text(json.dumps(list(seen.values()), indent=2))
    (out_dir / "errors.json").write_text(json.dumps(errors, indent=2))

    print(f"\nDONE! Total unique URLs harvested: {len(seen)} (errors: {len(errors)})")

if __name__ == "__main__":
    main()
