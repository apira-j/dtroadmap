"""Local open-source model through Ollama's REST API (no cost, works offline)."""
import time

import requests

import config
from llm_clients.base import LLMClient, LLMResponse


class OllamaClient(LLMClient):
    provider = "ollama"

    def generate(self, prompt, system="", json_mode=True, temperature=0.3):
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        payload = {"model": self.model, "messages": messages, "stream": False,
                   "options": {"temperature": temperature, "num_ctx": 8192}}
        if json_mode:
            payload["format"] = "json"
        t0 = time.time()
        r = requests.post(f"{config.OLLAMA_URL}/api/chat", json=payload, timeout=600)
        r.raise_for_status()
        data = r.json()
        return LLMResponse(
            text=data["message"]["content"],
            model=self.model,
            provider=self.provider,
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
            latency_s=round(time.time() - t0, 2),
        )


def ollama_available() -> bool:
    try:
        return requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=2).ok
    except Exception:
        return False
