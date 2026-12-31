"""Helpers shared by agents: compact JSON for prompts, context formatting, LLM call + JSON parse."""
import json
from typing import Dict, List

from agents.prompts import SYSTEM_BASE
from routing.router import Router
from utils.json_utils import parse_json


def compact(obj) -> str:
    """Minified JSON: fewer tokens when passing one agent's output to the next."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def format_context(chunks: List[Dict]) -> str:
    if not chunks:
        return "(no passages retrieved)"
    return "\n\n".join(f"[{c['id']}] ({c['source']}, p.{c['page']})\n{c['text']}" for c in chunks)


def run_llm_agent(router: Router, task: str, prompt: str, temperature: float = 0.3, **kw) -> Dict:
    _, data = router.call(task, prompt, system=SYSTEM_BASE, temperature=temperature, parser=parse_json, **kw)
    return data
