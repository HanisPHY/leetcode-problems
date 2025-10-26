#!/usr/bin/env python3
"""
Flask backend for LeetCode Problem Picker Web Interface
"""

from flask import Flask, render_template, request, jsonify
import json
import os
import random
import time
from typing import Dict, List, Set, Tuple

import requests

app = Flask(__name__)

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
    "queue": {"queue"},
    "stack": {"stack"},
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

def apply_percentage_filtering(problems: List[Dict], topics: List[str], difficulties: List[str], 
                              topic_percentages: Dict[str, int], difficulty_percentages: Dict[str, int]) -> List[Dict]:
    """
    Apply percentage-based filtering to problems.
    This is a simplified approach that tries to approximate the desired percentages.
    """
    if not topic_percentages and not difficulty_percentages:
        return problems
    
    # Group problems by their primary topic and difficulty
    topic_groups = {}
    difficulty_groups = {}
    
    for problem in problems:
        # Find primary topic (first matching topic from our selection)
        problem_topics = {normalize_topic(t["slug"]) for t in problem.get("topicTags", [])}
        primary_topic = None
        for topic in topics:
            if normalize_topic(topic) in problem_topics:
                primary_topic = normalize_topic(topic)
                break
        
        if primary_topic:
            if primary_topic not in topic_groups:
                topic_groups[primary_topic] = []
            topic_groups[primary_topic].append(problem)
        
        # Group by difficulty
        difficulty = problem.get("difficulty", "").upper()
        if difficulty in difficulties:
            if difficulty not in difficulty_groups:
                difficulty_groups[difficulty] = []
            difficulty_groups[difficulty].append(problem)
    
    # Apply topic percentage filtering
    filtered_problems = []
    if topic_percentages:
        total_problems = len(problems)
        for topic, percentage in topic_percentages.items():
            if topic in topic_groups:
                # Calculate how many problems to take from this topic
                target_count = max(1, int(total_problems * percentage / 100))
                available_problems = topic_groups[topic]
                # Take up to target_count problems from this topic
                filtered_problems.extend(available_problems[:target_count])
    else:
        filtered_problems = problems
    
    # Apply difficulty percentage filtering
    if difficulty_percentages:
        difficulty_filtered = []
        total_problems = len(filtered_problems)
        for difficulty, percentage in difficulty_percentages.items():
            if difficulty in difficulty_groups:
                # Calculate how many problems to take from this difficulty
                target_count = max(1, int(total_problems * percentage / 100))
                available_problems = [p for p in filtered_problems if p.get("difficulty", "").upper() == difficulty]
                # Take up to target_count problems from this difficulty
                difficulty_filtered.extend(available_problems[:target_count])
        
        if difficulty_filtered:
            filtered_problems = difficulty_filtered
    
    # Remove duplicates while preserving order
    seen = set()
    unique_problems = []
    for problem in filtered_problems:
        problem_id = problem['questionFrontendId']
        if problem_id not in seen:
            seen.add(problem_id)
            unique_problems.append(problem)
    
    return unique_problems

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/topics')
def get_topics():
    """Get available topics for the frontend"""
    topics = []
    for canon, aliases in TOPIC_ALIASES.items():
        topics.append({
            'value': canon,
            'label': canon.replace('-', ' ').title(),
            'aliases': list(aliases)
        })
    return jsonify(sorted(topics, key=lambda x: x['label']))

@app.route('/api/problems', methods=['POST'])
def get_problems():
    """Get problems based on selected topics and difficulties with optional percentage filtering"""
    try:
        data = request.get_json()
        topics = data.get('topics', [])
        difficulties = data.get('difficulties', [])
        topic_percentages = data.get('topic_percentages', {})
        difficulty_percentages = data.get('difficulty_percentages', {})
        include_paid = data.get('include_paid', False)
        reveal_tags = data.get('reveal_tags', False)
        
        if not topics or not difficulties:
            return jsonify({'error': 'Please select at least one topic and one difficulty'}), 400
        
        # Fetch problems
        fetched = fetch_problems_union(
            topics=topics,
            difficulties=difficulties,
            include_paid=include_paid,
            use_cache=True
        )
        
        # Filter locally
        filtered = filter_locally(fetched, topics, difficulties)
        
        if not filtered:
            return jsonify({'error': 'No problems matched your filters. Try different topics/difficulties or include paid problems.'}), 404
        
        # Apply percentage-based filtering if percentages are provided
        if topic_percentages or difficulty_percentages:
            filtered = apply_percentage_filtering(filtered, topics, difficulties, topic_percentages, difficulty_percentages)
        
        # Format response
        result = []
        for q in filtered:
            problem = {
                'id': q['questionFrontendId'],
                'title': q['title'],
                'difficulty': q['difficulty'],
                'url': build_url(q),
                'acceptance_rate': q.get('acRate', 0)
            }
            if reveal_tags:
                problem['tags'] = [{'name': t['name'], 'slug': t['slug']} for t in q.get('topicTags', [])]
            result.append(problem)
        
        return jsonify({
            'problems': result,
            'total_matched': len(filtered),
            'selected_topics': [normalize_topic(t) for t in topics],
            'selected_difficulties': [d.upper() for d in difficulties]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
