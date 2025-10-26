#!/usr/bin/env python3
"""
Blind LeetCode Problem Picker
- Select MULTIPLE topic tags + MULTIPLE difficulties
- Randomly pick problems WITHOUT showing tags (unless --reveal)
- Excludes paid-only by default
- Caches responses locally to reduce network calls

Usage examples:
  python blind_leetcode_picker.py --topics two-pointers,sliding-window,greedy,dynamic-programming --difficulties MEDIUM,HARD
  python blind_leetcode_picker.py --topics dp,greedy --difficulties HARD --include-paid
  python blind_leetcode_picker.py --topics two-pointers --difficulties MEDIUM --count 3 --reveal
"""

import argparse
import json
import os
import random
import sys
import time
from typing import Dict, List, Set, Tuple

import requests

GRAPHQL_URL = "https://leetcode.com/graphql"
CACHE_FILE = os.path.expanduser("~/.blind_leetcode_cache.json")
CACHE_TTL_SECONDS = 60 * 60 * 12  # 12 hours

# Canonical LeetCode topic slugs users often want, with friendly aliases.
TOPIC_ALIASES = {
    # canonical -> aliases
    "two-pointers": {"two-pointers", "two_pointers", "twopointers", "2p"},
    "sliding-window": {"sliding-window", "sliding_window", "slidingwindow", "window"},
    "dynamic-programming": {"dynamic-programming", "dp", "dynamic_programming"},
    "greedy": {"greedy"},
    "graph": {"graph", "graphs"},
    "tree": {"tree", "trees"},
    "binary-search": {"binary-search", "binary_search", "binarysearch", "bs"},
    "backtracking": {"backtracking"},
    "heap": {"heap", "priority-queue", "priority_queue"},
    "stack": {"stack"},
    "queue": {"queue"},
    "trie": {"trie"},
    "linked-list": {"linked-list", "linked_list", "linkedlist"},
    "prefix-sum": {"prefix-sum", "prefix_sum", "prefixsum"},
    "hash-table": {"hash-table", "hash_table", "hashtable", "map", "hashmap"},
    "monotonic-stack": {"monotonic-stack", "monotonic_stack"},
    "union-find": {"union-find", "union_find", "disjoint-set", "dsu"},
    "intervals": {"intervals"},
    "bit-manipulation": {"bit-manipulation", "bit_manipulation", "bit", "bits"},
    "math": {"math"},
    "string": {"string", "strings"},
    "array": {"array", "arrays"},
    "matrix": {"matrix"},
}

# Normalize a user-provided topic to an official slug if possible
def normalize_topic(t: str) -> str:
    t = t.strip().lower()
    for canon, aliases in TOPIC_ALIASES.items():
        if t == canon or t in aliases:
            return canon
    # allow raw slugs (advanced users)
    return t

def load_cache() -> Dict:
    if not os.path.exists(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_cache(cache: Dict) -> None:
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f)
    except Exception:
        pass

def cache_key(topics: Tuple[str, ...], difficulty: str, include_paid: bool) -> str:
    return f"topics={'|'.join(sorted(topics))};difficulty={difficulty};paid={include_paid}"

def fetch_page(skip: int, limit: int = 50) -> Dict:
    # Updated LeetCode GraphQL query using V2 API
    query = """
    query problemsetQuestionListV2($categorySlug: String, $limit: Int, $skip: Int) {
      problemsetQuestionListV2(categorySlug: $categorySlug, limit: $limit, skip: $skip) {
        hasMore
        questions {
          title
          titleSlug
          difficulty
          paidOnly
          questionFrontendId
          acRate
          topicTags { name slug }
        }
      }
    }
    """
    variables = {
        "categorySlug": "",
        "skip": skip,
        "limit": limit,
    }
    resp = requests.post(GRAPHQL_URL, json={"query": query, "variables": variables}, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["problemsetQuestionListV2"]

def fetch_problems_union(topics: List[str], difficulties: List[str], include_paid: bool, use_cache: bool) -> List[Dict]:
    """
    Fetch all problems and filter locally by topics and difficulties.
    This approach is more reliable with the new LeetCode API.
    """
    topics = [normalize_topic(t) for t in topics if t.strip()]
    difficulties = [d.strip().upper() for d in difficulties if d.strip()]
    if not topics or not difficulties:
        raise ValueError("Please supply at least one topic and one difficulty.")

    cache = load_cache() if use_cache else {}
    now = time.time()
    cache_key_str = f"all_problems;paid={include_paid}"
    
    # Check if we have cached data
    cached = cache.get(cache_key_str)
    if use_cache and cached and now - cached.get("ts", 0) < CACHE_TTL_SECONDS:
        all_problems = cached["problems"]
    else:
        # Fetch all problems
        all_problems = []
        skip = 0
        while True:
            page = fetch_page(skip=skip, limit=50)
            all_problems.extend(page["questions"])
            if not page["hasMore"]:
                break
            skip += 50
        
        # Cache the results
        cache[cache_key_str] = {"ts": now, "problems": all_problems}
        if use_cache:
            save_cache(cache)

    # Filter problems locally
    filtered_problems = []
    topic_set = set(topics)
    diff_set = set(difficulties)
    
    for q in all_problems:
        # Check if problem matches criteria
        if not include_paid and q.get("paidOnly"):
            continue
            
        q_diff = q.get("difficulty", "").upper()
        if q_diff not in diff_set:
            continue
            
        # Check if problem has any of the required topics
        q_topics = {normalize_topic(t["slug"]) for t in q.get("topicTags", [])}
        if not (topic_set & q_topics):
            continue
            
        filtered_problems.append(q)

    return filtered_problems

def filter_locally(questions: List[Dict], topics: List[str], difficulties: List[str]) -> List[Dict]:
    """Double-check local filtering by (ANY topic) AND (ANY difficulty)."""
    topic_set = {normalize_topic(t) for t in topics}
    diff_set = {d.upper() for d in difficulties}
    out = []
    for q in questions:
        qdiff = q.get("difficulty", "").upper()
        tag_slugs = {normalize_topic(t["slug"]) for t in (q.get("topicTags") or [])}
        if qdiff in diff_set and (topic_set & tag_slugs):
            out.append(q)
    return out

def pick_random(questions: List[Dict], count: int) -> List[Dict]:
    if count >= len(questions):
        # shuffle all if count >= available
        items = questions[:]
        random.shuffle(items)
        return items
    return random.sample(questions, count)

def build_url(q: Dict) -> str:
    return f"https://leetcode.com/problems/{q['titleSlug']}/"

def print_pick(q: Dict, reveal: bool):
    print(f"- [{q['questionFrontendId']}] {q['title']}  ({q['difficulty']})")
    print(f"  {build_url(q)}")
    if reveal:
        tags = ", ".join(sorted(f"{t['name']} (#{t['slug']})" for t in q.get("topicTags", [])))
        print(f"  Tags: {tags if tags else '—'}")
    print()

def parse_args():
    p = argparse.ArgumentParser(description="Blind LeetCode problem picker by topics and difficulty.")
    p.add_argument("--topics", required=True,
                   help="Comma-separated list of topics (e.g. two-pointers,sliding-window,greedy,dp). Aliases supported.")
    p.add_argument("--difficulties", required=True,
                   help="Comma-separated list (e.g. EASY,MEDIUM,HARD).")
    p.add_argument("--count", type=int, default=1,
                   help="How many random problems to pick (default 1).")
    p.add_argument("--include-paid", action="store_true",
                   help="Include paid-only problems (default: exclude).")
    p.add_argument("--no-cache", action="store_true",
                   help="Bypass local cache and fetch fresh data.")
    p.add_argument("--reveal", action="store_true",
                   help="Reveal tags in the output (off by default).")
    return p.parse_args()

def main():
    args = parse_args()
    topics = [t.strip() for t in args.topics.split(",") if t.strip()]
    diffs  = [d.strip() for d in args.difficulties.split(",") if d.strip()]
    try:
        fetched = fetch_problems_union(
            topics=topics,
            difficulties=diffs,
            include_paid=args.include_paid,
            use_cache=not args.no_cache
        )
        filtered = filter_locally(fetched, topics, diffs)
        if not filtered:
            print("No problems matched your filters. Try different topics/difficulties or include paid problems.", file=sys.stderr)
            sys.exit(2)

        picks = pick_random(filtered, args.count)
        print(f"\nRandom pick{'s' if len(picks) > 1 else ''} from {len(filtered)} matched problems "
              f"(topics: {', '.join(map(normalize_topic, topics))}; difficulties: {', '.join(d.upper() for d in diffs)}):\n")
        for q in picks:
            print_pick(q, reveal=args.reveal)

        # Tip for next run (blind mode)
        if not args.reveal:
            print("Tip: Run again with --reveal to see tags after you practice.\n")
    except requests.HTTPError as e:
        print(f"HTTP error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
