"""Evaluator Agent - deterministic checks (free) + LLM critique (FR7).

Deterministic checks catch structural gaps and citations to passages that were never retrieved
(a cheap hallucination signal). The LLM critique judges consistency and feasibility.
"""
from typing import Dict, List

from agents import prompts
from agents.common import compact, run_llm_agent

CANVAS_FIELDS = ["customer_centricity", "new_technologies", "cloud_and_data", "digital_business_development",
                 "process_engineering", "digital_leadership_and_culture", "digital_marketing"]
PILLARS = {"process", "people", "platform", "partners"}


def auto_checks(roadmap: Dict, canvas: Dict, retrieved: Dict) -> List[str]:
    issues = []
    fields = (canvas or {}).get("fields", {})
    missing = [f for f in CANVAS_FIELDS if f not in fields]
    if missing:
        issues.append(f"Canvas analysis missing fields: {missing}")

    for key in ("vision", "objectives", "phases", "initiatives"):
        if not roadmap.get(key):
            issues.append(f"Roadmap has no '{key}'")
    inits = roadmap.get("initiatives", [])
    if 0 < len(inits) < 3:
        issues.append("Fewer than 3 initiatives")
    if inits and not any(i.get("quick_win") for i in inits):
        issues.append("No quick win identified")

    valid_ids = {c["id"] for chunks in retrieved.values() for c in chunks}
    used_pillars = set()
    for i in inits:
        iid = i.get("id", "?")
        for f in ("owner", "budget_estimate_eur", "kpis", "duration_months"):
            if not i.get(f):
                issues.append(f"{iid}: missing '{f}'")
        links = i.get("framework_links") or {}
        if not links.get("canvas_field"):
            issues.append(f"{iid}: not linked to a canvas field")
        used_pillars.add(str(links.get("pillar", "")).lower())
        bad = [s for s in i.get("sources", []) if s not in valid_ids]
        if bad:
            issues.append(f"{iid}: cites passages that were not retrieved {bad}")
        if not i.get("sources"):
            issues.append(f"{iid}: no source passage cited")
    missing_p = PILLARS - used_pillars
    if inits and missing_p:
        issues.append(f"Operational pillars not covered: {sorted(missing_p)}")
    return issues


def run(router, planner: Dict, canvas: Dict, retrieved: Dict, roadmap: Dict) -> Dict:
    issues = auto_checks(roadmap, canvas, retrieved)
    summary = {k: v for k, v in planner.items() if k != "retrieval_queries"}
    prompt = prompts.EVALUATOR.format(planner=compact(summary), roadmap=compact(roadmap),
                                      auto_issues="\n".join(f"- {x}" for x in issues) or "- none")
    critique = run_llm_agent(router, "evaluation", prompt, temperature=0.1)
    llm_score = int(critique.get("score", 50) or 50)
    auto_score = max(0, 100 - 8 * len(issues))
    return {**critique, "auto_issues": issues, "llm_score": llm_score, "auto_score": auto_score,
            "score": round(0.5 * llm_score + 0.5 * auto_score)}


def feedback_text(evaluation: Dict) -> str:
    parts = evaluation.get("auto_issues", []) + evaluation.get("inconsistencies", []) + \
        evaluation.get("omissions", []) + evaluation.get("feasibility_concerns", []) + \
        evaluation.get("recommendations", [])
    return "\n".join(f"- {p}" for p in parts)
