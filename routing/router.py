"""Multi-LLM router: picks a model tier per task using explicit criteria, with cache + fallback + logging.

Criteria per task: complexity, criticality (quality impact on the final roadmap), plus the global
ROUTING_MODE (balanced / eco / quality / local_only), which trades cost and latency against quality.
"""
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import config
from cache import cache
from llm_clients.base import LLMResponse
from llm_clients.gemini_client import GeminiClient
from llm_clients.ollama_client import OllamaClient

TIERS = {
    "fast": (GeminiClient, config.FAST_MODEL),      # cheap, low latency
    "strong": (GeminiClient, config.STRONG_MODEL),  # best reasoning, most expensive
    "local": (OllamaClient, config.LOCAL_MODEL),    # free, offline, lower quality
}

# task -> (complexity, criticality)
TASK_PROFILE: Dict[str, Tuple[str, str]] = {
    "planning":        ("medium", "medium"),
    "canvas_analysis": ("medium", "medium"),
    "strategy":        ("high",   "high"),
    "roadmap_draft":   ("medium", "medium"),
    "roadmap_refine":  ("high",   "high"),
    "evaluation":      ("medium", "medium"),
}

FALLBACK = {"strong": ["fast", "local"], "fast": ["strong", "local"], "local": ["fast"]}
RETRIES_PER_MODEL = 2      # try each model twice (overload spikes and bad JSON are often one-off)
RETRY_WAIT_S = 8


def choose_tier(task: str, mode: str = config.ROUTING_MODE) -> Tuple[str, str]:
    """Return (tier, human-readable reason). Pure function -> easy to unit test and explain."""
    complexity, criticality = TASK_PROFILE.get(task, ("medium", "medium"))
    if mode == "local_only":
        return "local", "local_only mode: no external API calls"
    if complexity == "high" and criticality == "high":
        tier, reason = "strong", "high complexity + high criticality"
    elif complexity == "low":
        tier, reason = "local", "low complexity: free local model is sufficient"
    else:
        tier, reason = "fast", "medium complexity: fast/cheap model"
    if mode == "eco" and tier == "strong" and task != "roadmap_refine":
        tier, reason = "fast", reason + " -> eco mode downgrade"
    if mode == "quality" and tier == "fast":
        tier, reason = "strong", reason + " -> quality mode upgrade"
    return tier, reason


def estimate_cost(model: str, tin: int, tout: int) -> float:
    pin, pout = config.PRICES.get(model, (0.0, 0.0))
    return round(tin / 1e6 * pin + tout / 1e6 * pout, 6)


class Router:
    def __init__(self, mode: Optional[str] = None):
        self.mode = mode or config.ROUTING_MODE
        self.trace: List[Dict] = []          # one record per call -> shown in the dashboard

    def call(self, task: str, prompt: str, system: str = "", json_mode: bool = True,
             temperature: float = 0.3, force_tier: Optional[str] = None,
             parser: Optional[Callable] = None) -> Tuple[LLMResponse, Any]:
        """Call the chosen model. If `parser` is given (e.g. parse_json), an unparsable answer counts as a
        failure: it is NOT cached and the next model in the fallback chain is tried."""
        tier, reason = (force_tier, "forced by pipeline") if force_tier else choose_tier(task, self.mode)
        chain = [tier] + [t for t in FALLBACK[tier] if not (self.mode == "local_only" and t != "local")]
        errors = []
        for i, t in enumerate(chain):
            cls, model = TIERS[t]
            cached = cache.get(task, model, system, prompt)
            if cached:
                resp = LLMResponse(**cached)
                self._log(task, t, model, reason, resp, cached=True, fallback=i > 0, errors=errors)
                return resp, (parser(resp.text) if parser else resp.text)
            for attempt in range(RETRIES_PER_MODEL):
                try:
                    resp = cls(model).generate(prompt, system=system, json_mode=json_mode, temperature=temperature)
                    parsed = parser(resp.text) if parser else resp.text
                    cache.put(resp.__dict__, task, model, system, prompt)
                    self._log(task, t, model, reason, resp, cached=False, fallback=i > 0, errors=errors)
                    return resp, parsed
                except Exception as e:  # overload (503), quota (429), bad JSON, network, Ollama not running...
                    errors.append(f"{model} (try {attempt + 1}): {type(e).__name__}: {str(e)[:150]}")
                    if "Connection" in type(e).__name__:
                        break                      # service not running: no point retrying
                    if attempt + 1 < RETRIES_PER_MODEL:
                        time.sleep(RETRY_WAIT_S)
        raise RuntimeError(f"All models failed for task '{task}': {errors}")

    def _log(self, task, tier, model, reason, resp, cached, fallback, errors):
        self.trace.append({
            "task": task, "tier": tier, "model": model, "reason": reason,
            "cached": cached, "fallback": fallback, "errors": "; ".join(errors),
            "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_s": 0.0 if cached else resp.latency_s,
            "est_cost_usd": 0.0 if cached else estimate_cost(model, resp.input_tokens, resp.output_tokens),
        })

    def summary(self) -> Dict:
        return {
            "calls": len(self.trace),
            "cached_calls": sum(r["cached"] for r in self.trace),
            "input_tokens": sum(r["input_tokens"] for r in self.trace),
            "output_tokens": sum(r["output_tokens"] for r in self.trace),
            "latency_s": round(sum(r["latency_s"] for r in self.trace), 1),
            "est_cost_usd": round(sum(r["est_cost_usd"] for r in self.trace), 5),
        }