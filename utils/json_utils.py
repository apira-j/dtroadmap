"""Robust JSON parsing for LLM outputs (strips ``` fences, finds the outer object)."""
import json
import re


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        text = text[start:end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # common LLM slips: trailing commas, comments
        fixed = re.sub(r",\s*([}\]])", r"\1", text)
        fixed = re.sub(r"^\s*//.*$", "", fixed, flags=re.MULTILINE)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError as e:
            raise ValueError(f"LLM did not return valid JSON ({e}): {text[:200]}")