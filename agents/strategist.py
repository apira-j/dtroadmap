"""Strategist Agent - purpose, What/How, operational pillars, value, pitfalls, trajectory (FR4, FR5)."""
from agents import prompts
from agents.common import compact, format_context, run_llm_agent


def run(router, planner: dict, canvas: dict, retrieved: dict) -> dict:
    summary = {k: v for k, v in planner.items() if k != "retrieval_queries"}
    prompt = prompts.STRATEGIST.format(
        planner=compact(summary),
        canvas=compact(canvas),
        wade_context=format_context(retrieved.get("wade", [])),
        elia_context=format_context(retrieved.get("elia", [])),
    )
    return run_llm_agent(router, "strategy", prompt)
