"""Planner Agent - understands the business case, extracts stakes, first Why/What/How reading (FR1)."""
from agents import prompts
from agents.common import run_llm_agent

MAX_INPUT_WORDS = 6000  # limit injected text (FR9)


def run(router, business_text: str) -> dict:
    words = business_text.split()
    text = " ".join(words[:MAX_INPUT_WORDS])
    out = run_llm_agent(router, "planning", prompts.PLANNER.format(business_text=text))
    out.setdefault("complexity", "medium")
    out.setdefault("retrieval_queries", {})
    return out
