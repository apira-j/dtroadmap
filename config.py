"""Central configuration: paths, models, routing defaults, chunking. Values can be overridden in .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent

# ---------- Paths ----------
DATA_DIR = ROOT / "data"
FRAMEWORK_DIR = DATA_DIR / "corpus" / "dt_framework"        # knowledge base (indexed for RAG)
BUSINESS_DIR = DATA_DIR / "corpus" / "bikeshop_roadmap"     # business input (NOT indexed)
CHROMA_DIR = DATA_DIR / "chroma_db"
CACHE_DIR = DATA_DIR / "cache"
LOG_DIR = DATA_DIR / "logs"
for _d in (CHROMA_DIR, CACHE_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------- Corpus: file name -> framework tag ----------
FRAMEWORK_FILES = {
    "Digital-Business-Transformation-a-Conceptual-Framework.pdf": "wade",          # Why / What / How (IMD/Cisco)
    "Digital-Transformation-Canvas-Marc-Peter-English.pdf": "canvas",              # 7 action fields
    "The-Digital-Transformation-Canvas-a-Conceptual-Framework-for-2024-Business.pdf": "elia",  # purpose/pillars/value/pitfalls
}
FRAMEWORK_LABELS = {
    "wade": "Wade (2015) - IMD/Cisco Why/What/How",
    "canvas": "Peter (2018) - Digital Transformation Canvas, 7 action fields",
    "elia": "Elia et al. (2024) - Digital Transformation Canvas, 11 elements",
}

# ---------- Chunking / embeddings / retrieval ----------
# bge-small has a 512-token limit, so chunks stay ~300 words (~400 tokens) to avoid truncation.
CHUNK_WORDS = int(os.getenv("CHUNK_WORDS", 300))
CHUNK_OVERLAP_WORDS = int(os.getenv("CHUNK_OVERLAP_WORDS", 50))
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
COLLECTION_NAME = "dt_frameworks"
TOP_K = int(os.getenv("TOP_K", 4))

# ---------- LLMs ----------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
USE_VERTEX = os.getenv("USE_VERTEX", "false").lower() == "true"
GCP_PROJECT = os.getenv("GCP_PROJECT", "")
GCP_LOCATION = os.getenv("GCP_LOCATION", "europe-west1")

FAST_MODEL = os.getenv("FAST_MODEL", "gemini-3.5-flash-lite")
STRONG_MODEL = os.getenv("STRONG_MODEL", "gemini-3.6-flash")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "llama3.2:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")

# Approximate USD price per 1M tokens (input, output). CHECK current Google pricing before quoting in the report.
PRICES = {
    FAST_MODEL: (0.30, 2.50),
    STRONG_MODEL: (1.25, 10.00),
    LOCAL_MODEL: (0.0, 0.0),
}

# Approximate USD price per 1M tokens (input, output). CHECK current Google pricing before quoting in the report.
PRICES = {
    FAST_MODEL: (0.30, 2.50),
    STRONG_MODEL: (1.25, 10.00),
    LOCAL_MODEL: (0.0, 0.0),
}

# balanced | eco | quality | local_only
ROUTING_MODE = os.getenv("ROUTING_MODE", "balanced")

# ---------- Pipeline ----------
EVAL_THRESHOLD = int(os.getenv("EVAL_THRESHOLD", 70))   # score /100 below which the roadmap is revised once
MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", 1))
USE_CACHE = os.getenv("USE_CACHE", "true").lower() == "true"

API_URL = os.getenv("API_URL", "http://localhost:8000")
