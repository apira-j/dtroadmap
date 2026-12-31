"""Multi-agent orchestration with conditional execution.

analyze():          Planner -> Retrieval -> Canvas -> Strategist
generate_roadmap(): Draft (fast) -> Refine (strong, skipped for low-complexity cases)
                    -> Evaluator -> one revision if score < threshold
"""
import json
import time
import uuid
from typing import Callable, Dict, Optional

import config
from agents import canvas_agent, evaluator, planner, retrieval_agent, roadmap_generator, strategist
from routing.router import Router

Progress = Optional[Callable[[str], None]]


def _say(progress: Progress, msg: str):
    if progress:
        progress(msg)


def analyze(business_text: str, mode: Optional[str] = None, progress: Progress = None) -> Dict:
    router = Router(mode)
    _say(progress, "Planner: reading the business case")
    plan = planner.run(router, business_text)
    _say(progress, "Retrieval: searching the 3 frameworks")
    retrieved = retrieval_agent.run(plan)
    _say(progress, "Canvas Analysis: 7 action fields")
    canvas = canvas_agent.run(router, plan, retrieved)
    _say(progress, "Strategist: purpose, pillars, value, pitfalls")
    strategy = strategist.run(router, plan, canvas, retrieved)
    return {"planner": plan, "retrieved": retrieved, "canvas": canvas, "strategy": strategy,
            "trace": router.trace, "mode": router.mode}


def generate_roadmap(analysis: Dict, mode: Optional[str] = None, progress: Progress = None) -> Dict:
    router = Router(mode or analysis.get("mode"))
    plan, canvas, strategy, retrieved = (analysis[k] for k in ("planner", "canvas", "strategy", "retrieved"))

    _say(progress, "Roadmap Generator: first draft (fast model)")
    roadmap = roadmap_generator.draft(router, plan, canvas, strategy)
    stages = ["draft"]

    # Conditional execution: a simple case does not need the expensive refinement step
    if plan.get("complexity") != "low":
        _say(progress, "Roadmap Generator: refinement (strong model)")
        first_issues = evaluator.auto_checks(roadmap, canvas, retrieved)
        roadmap = roadmap_generator.refine(router, plan, canvas, strategy, roadmap,
                                           "\n".join(f"- {x}" for x in first_issues) or "- improve depth and realism")
        stages.append("refine")

    _say(progress, "Evaluator: checking quality")
    evaluation = evaluator.run(router, plan, canvas, retrieved, roadmap)

    revisions = 0
    while evaluation["score"] < config.EVAL_THRESHOLD and revisions < config.MAX_REVISIONS:
        revisions += 1
        _say(progress, f"Score {evaluation['score']} < {config.EVAL_THRESHOLD}: revision {revisions}")
        roadmap = roadmap_generator.refine(router, plan, canvas, strategy, roadmap, evaluator.feedback_text(evaluation))
        stages.append(f"revision_{revisions}")
        evaluation = evaluator.run(router, plan, canvas, retrieved, roadmap)

    return {"roadmap": roadmap, "evaluation": evaluation, "stages": stages, "trace": router.trace}


def run(business_text: str, mode: Optional[str] = None, progress: Progress = None) -> Dict:
    t0 = time.time()
    analysis = analyze(business_text, mode, progress)
    result = generate_roadmap(analysis, mode, progress)
    trace = analysis["trace"] + result["trace"]
    tmp = Router(mode)
    tmp.trace = trace
    out = {
        "run_id": uuid.uuid4().hex[:8],
        "mode": analysis["mode"],
        **{k: analysis[k] for k in ("planner", "retrieved", "canvas", "strategy")},
        "roadmap": result["roadmap"], "evaluation": result["evaluation"], "stages": result["stages"],
        "trace": trace, "usage": tmp.summary(), "total_time_s": round(time.time() - t0, 1),
    }
    # audit log: every run is saved (useful for Part 2: traceability)
    (config.LOG_DIR / f"run_{out['run_id']}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                                             encoding="utf-8")
    _say(progress, "Done")
    return out
