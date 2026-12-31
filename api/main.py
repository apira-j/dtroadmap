"""REST API (FR11). Run: uvicorn api.main:app --reload   ->  docs at http://localhost:8000/docs"""
from typing import Any, Dict, Literal, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

import config
from cache import cache
from llm_clients.ollama_client import ollama_available
from pipeline import orchestrator
from retrieval.retriever import index_size
from routing.router import TASK_PROFILE, TIERS, choose_tier
from utils.pdf_utils import extract_text

app = FastAPI(title="Digital Transformation Roadmap API",
              description="Multi-agent, multi-LLM RAG system (ECE M2)", version="1.0")

Mode = Literal["balanced", "eco", "quality", "local_only"]


class CaseIn(BaseModel):
    business_text: str = Field(..., min_length=200, description="Business case or company description")
    mode: Optional[Mode] = None


class AnalysisIn(BaseModel):
    analysis: Dict[str, Any] = Field(..., description="Output of POST /analyze")
    mode: Optional[Mode] = None


def _guard(fn, *args):
    try:
        return fn(*args)
    except RuntimeError as e:          # all models failed / index missing
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


@app.get("/health")
def health():
    return {"status": "ok", "index_chunks": index_size(), "ollama": ollama_available(),
            "gemini_configured": bool(config.GEMINI_API_KEY) or config.USE_VERTEX}


@app.get("/pipeline-info")
def pipeline_info():
    return {
        "models": {t: m for t, (_, m) in TIERS.items()},
        "routing_mode_default": config.ROUTING_MODE,
        "routing": {task: {"profile": TASK_PROFILE[task], "tier": choose_tier(task)[0]} for task in TASK_PROFILE},
        "agents": ["planner", "retrieval", "canvas_analysis", "strategist", "roadmap_generator", "evaluator"],
        "embedding_model": config.EMBED_MODEL, "top_k": config.TOP_K,
    }


@app.post("/extract-text")
async def extract(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    text = extract_text(await file.read())
    if len(text) < 200:
        raise HTTPException(status_code=422, detail="Could not extract enough text (scanned PDF?)")
    return {"filename": file.filename, "words": len(text.split()), "text": text}


@app.post("/analyze")
def analyze(body: CaseIn):
    return _guard(orchestrator.analyze, body.business_text, body.mode)


@app.post("/generate-roadmap")
def generate_roadmap(body: AnalysisIn):
    missing = [k for k in ("planner", "retrieved", "canvas", "strategy") if k not in body.analysis]
    if missing:
        raise HTTPException(status_code=422, detail=f"analysis is missing fields: {missing}")
    return _guard(orchestrator.generate_roadmap, body.analysis, body.mode)


@app.post("/run")
def run(body: CaseIn):
    """Full pipeline in one call (used by the dashboard)."""
    return _guard(orchestrator.run, body.business_text, body.mode)


@app.delete("/cache")
def clear_cache():
    return {"deleted": cache.clear()}
