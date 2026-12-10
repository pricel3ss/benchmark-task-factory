#!/usr/bin/env python3
"""
CLI to query the Benchmark Second Brain (273 structured benchmarks + 340 raw Exa sources)
and optionally expand it live via Exa /search + /findSimilar.

Examples:
  python3 query_brain.py --search "finance"
  python3 query_brain.py --grading rubric --saturation unsaturated
  python3 query_brain.py --domain "software engineering" --limit 20
  python3 query_brain.py --exa-raw "Halluminate"
  EXA_API_KEY=... python3 query_brain.py --expand-url "https://getcompound.ai/blog/introducing-pe-bench"
"""
import argparse
import json
import os
import urllib.request
from pathlib import Path

SB_DIR = Path(__file__).resolve().parents[1]
CATALOG = SB_DIR / "MASTER_CATALOG.json"
RAW_CORPUS = SB_DIR / "raw_exa/corpus_dedup.json"

def expand_url(url: str):
    api_key = os.environ.get("EXA_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set EXA_API_KEY in environment to use --expand-url")
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json",
        "User-Agent": "benchmark-second-brain/2.0",
    }
    # 1. Fetch contents of the URL
    req_c = urllib.request.Request(
        "https://api.exa.ai/contents",
        data=json.dumps({"ids": [url], "text": {"maxCharacters": 6000}}).encode(),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req_c, timeout=40) as resp:
        c_res = json.loads(resp.read().decode()).get("results", [])

    # 2. Find similar pages
    req_s = urllib.request.Request(
        "https://api.exa.ai/findSimilar",
        data=json.dumps({
            "url": url,
            "numResults": 10,
            "excludeSourceDomain": True,
            "contents": {"highlights": {"numSentences": 3, "highlightsPerUrl": 2}}
        }).encode(),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req_s, timeout=40) as resp:
        s_res = json.loads(resp.read().decode()).get("results", [])

    print(f"\n=== CONTENT EXTRACT ({url}) ===")
    if c_res:
        print("Title:", c_res[0].get("title"))
        print((c_res[0].get("text") or "")[:1500])

    print(f"\n=== SIMILAR BENCHMARKS DISCOVERED ({len(s_res)}) ===")
    for it in s_res:
        print(f"- {it.get('title','')} | {it.get('url','')}")

def main():
    ap = argparse.ArgumentParser(description="Query or expand the Benchmark Second Brain")
    ap.add_argument("--search", "-q", help="Free-text search across name, publisher, sourcing, verifier, design_lesson")
    ap.add_argument("--domain", "-d", help="Filter by domain substring")
    ap.add_argument("--grading", "-g", help="Filter by grading substring")
    ap.add_argument("--saturation", "-s", help="Filter by saturation substring (e.g. unsaturated)")
    ap.add_argument("--exa-raw", help="Search the 340 raw Exa harvested URLs")
    ap.add_argument("--expand-url", help="Live Exa /contents + /findSimilar expansion on a benchmark URL")
    ap.add_argument("--limit", "-n", type=int, default=15)
    args = ap.parse_args()

    if args.expand_url:
        expand_url(args.expand_url)
        return

    if args.exa_raw:
        raw = json.loads(RAW_CORPUS.read_text())
        q = args.exa_raw.lower()
        hits = [
            r for r in raw
            if q in (r.get("title", "") + " " + r.get("url", "") + " " + r.get("text", "")).lower()
        ]
        print(f"Found {len(hits)} raw Exa hits for '{args.exa_raw}' (showing up to {args.limit}):\n")
        for r in hits[:args.limit]:
            print(f"- [{r.get('publishedDate','')}] {r.get('title','')}\n  URL: {r.get('url','')}")
        return

    data = json.loads(CATALOG.read_text())
    hits = []
    for r in data:
        blob = " ".join(str(v) for v in r.values()).lower()
        if args.search and args.search.lower() not in blob:
            continue
        if args.domain and args.domain.lower() not in r.get("domain", "").lower():
            continue
        if args.grading and args.grading.lower() not in r.get("grading", "").lower():
            continue
        if args.saturation and args.saturation.lower() not in r.get("saturation", "").lower():
            continue
        hits.append(r)

    print(f"Matched {len(hits)} / {len(data)} benchmarks (showing up to {args.limit}):\n")
    for r in hits[:args.limit]:
        print(f"• {r['name']} ({r['publisher']}, {r['date']}) [{r['domain']} | {r['grading']} | {r['saturation']}]")
        if r.get("verifier_detail"):
            print(f"  Verifier: {r['verifier_detail'][:160]}")
        if r.get("design_lesson"):
            print(f"  Lesson:   {r['design_lesson'][:160]}")
        if r.get("url") or r.get("kb_card"):
            print(f"  Source:   {r.get('url') or r.get('kb_card')}")
        print()

if __name__ == "__main__":
    main()
