"""Unit tests for routing rules and chunking (no API calls). Run: pytest -q"""
from ingestion.chunking import chunk_pages
from routing.router import choose_tier


def test_strong_for_critical_tasks():
    assert choose_tier("strategy", "balanced")[0] == "strong"
    assert choose_tier("roadmap_refine", "balanced")[0] == "strong"


def test_fast_for_medium_tasks():
    assert choose_tier("planning", "balanced")[0] == "fast"


def test_evaluation_on_fast_model():
    # moved from local Llama to Gemini after Llama took ~20 min on a CPU laptop
    assert choose_tier("evaluation", "balanced")[0] == "fast"


def test_modes():
    assert choose_tier("strategy", "eco")[0] == "fast"
    assert choose_tier("roadmap_refine", "eco")[0] == "strong"
    assert choose_tier("planning", "quality")[0] == "strong"
    assert choose_tier("strategy", "local_only")[0] == "local"


def test_chunk_size_and_overlap():
    pages = [("word " * 1000).strip()]
    chunks = chunk_pages(pages, chunk_words=300, overlap_words=50)
    assert all(len(c["text"].split()) <= 300 for c in chunks)
    assert len(chunks) >= 4