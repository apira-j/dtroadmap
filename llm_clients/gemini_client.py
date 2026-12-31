"""Gemini via the google-genai SDK. Free-tier API key, or Vertex AI (GCP $300 credits) if USE_VERTEX=true."""
import time

import config
from llm_clients.base import LLMClient, LLMResponse

_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai
        if config.USE_VERTEX:
            _client = genai.Client(vertexai=True, project=config.GCP_PROJECT, location=config.GCP_LOCATION)
        else:
            if not config.GEMINI_API_KEY:
                raise RuntimeError("GEMINI_API_KEY is not set (see .env.example)")
            _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


class GeminiClient(LLMClient):
    provider = "gemini"

    def generate(self, prompt, system="", json_mode=True, temperature=0.3):
        from google.genai import types
        cfg = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=temperature,
            response_mime_type="application/json" if json_mode else "text/plain",
        )
        t0 = time.time()
        resp = _get_client().models.generate_content(model=self.model, contents=prompt, config=cfg)
        usage = resp.usage_metadata
        return LLMResponse(
            text=resp.text or "",
            model=self.model,
            provider=self.provider,
            input_tokens=getattr(usage, "prompt_token_count", 0) or 0,
            output_tokens=getattr(usage, "candidates_token_count", 0) or 0,
            latency_s=round(time.time() - t0, 2),
        )
