"""Retrieval / Framework Agent - searches each framework separately and prepares per-framework context (FR3, FR4).

No LLM call: the Planner already wrote the search queries, so this step is free.
"""
from typing import Dict, List

from retrieval.retriever import search

MAX_PER_FRAMEWORK = 6

DEFAULT_QUERIES = {
    "wade": ["why transform: drivers of digital business transformation",
             "what to transform: business model, customer value, operations, organisation",
             "how to transform: executing the transformation journey"],
    "canvas": ["customer centricity, new technologies, cloud and data, digital business development",
               "process engineering, digital leadership and culture, digital marketing",
               "maturity analysis, strategy development, roadmap and implementation"],
    "elia": ["strategic purpose of digital transformation",
             "operational pillars process people platform partners project",
             "digital transformation value product performance planet and pitfalls protection privacy"],
}


def run(planner: Dict) -> Dict[str, List[Dict]]:
    planned = planner.get("retrieval_queries") or {}
    result = {}
    for fw, defaults in DEFAULT_QUERIES.items():
        queries = (planned.get(fw) or [])[:3] + defaults[:2]   # case-specific + framework-defining queries
        best: Dict[str, Dict] = {}
        for q in queries:
            for hit in search(q, framework=fw):
                if hit["id"] not in best or hit["score"] > best[hit["id"]]["score"]:
                    best[hit["id"]] = {**hit, "query": q}
        result[fw] = sorted(best.values(), key=lambda h: -h["score"])[:MAX_PER_FRAMEWORK]
    return result
