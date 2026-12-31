"""Common interface every LLM client implements, so the router can swap them freely."""
from dataclasses import dataclass


@dataclass
class LLMResponse:
    text: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0


class LLMClient:
    provider = "base"

    def __init__(self, model: str):
        self.model = model

    def generate(self, prompt: str, system: str = "", json_mode: bool = True,
                 temperature: float = 0.3) -> LLMResponse:
        raise NotImplementedError
