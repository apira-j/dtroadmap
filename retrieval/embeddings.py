"""Local embedding model (loaded once, reused). No API cost."""
from functools import lru_cache
from typing import List

import config


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.EMBED_MODEL)


def embed_documents(texts: List[str]) -> List[List[float]]:
    return _model().encode(texts, normalize_embeddings=True, show_progress_bar=True).tolist()


def embed_query(text: str) -> List[float]:
    return _model().encode([config.BGE_QUERY_PREFIX + text], normalize_embeddings=True)[0].tolist()
