"""Roadmap Generator Agent - two-stage generation: cheap draft, then strong-model refinement (FR6, FR9)."""
from agents import prompts
from agents.common import compact, run_llm_agent


def _prompt(planner, canvas, strategy, feedback=""):
    summary = {k: v for k, v in planner.items() if k != "retrieval_queries"}
    fb = prompts.REFINE_FEEDBACK.format(feedback=feedback) if feedback else ""
    return prompts.ROADMAP.format(planner=compact(summary), canvas=compact(canvas),
                                  strategy=compact(strategy), feedback=fb)


def draft(router, planner, canvas, strategy) -> dict:
    return run_llm_agent(router, "roadmap_draft", _prompt(planner, canvas, strategy), temperature=0.4)


def refine(router, planner, canvas, strategy, previous: dict, feedback: str) -> dict:
    fb = f"PREVIOUS VERSION (keep what is good, fix the issues):\n{compact(previous)}\n\nISSUES:\n{feedback}"
    return run_llm_agent(router, "roadmap_refine", _prompt(planner, canvas, strategy, fb), temperature=0.2)
