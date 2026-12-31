"""Canvas Analysis Agent - analyses the company on the 7 action fields (Peter, 2018) (FR4, FR5)."""
from agents import prompts
from agents.common import compact, format_context, run_llm_agent


def run(router, planner: dict, retrieved: dict) -> dict:
    summary = {k: v for k, v in planner.items() if k != "retrieval_queries"}
    prompt = prompts.CANVAS.format(planner=compact(summary), context=format_context(retrieved.get("canvas", [])))
    return run_llm_agent(router, "canvas_analysis", prompt)
