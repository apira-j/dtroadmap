"""Semantic search over the persisted Chroma index, filterable by framework."""
from typing import Dict, List, Optional

import config
from ingestion.ingest import get_collection
from retrieval.embeddings import embed_query

_collection = None


def _col():
    global _collection
    if _collection is None:
        _collection = get_collection()
        if _collection.count() == 0:
            raise RuntimeError("Vector index is empty. Run: python -m ingestion.ingest")
    return _collection


def search(query: str, framework: Optional[str] = None, k: int = config.TOP_K) -> List[Dict]:
    res = _col().query(
        query_embeddings=[embed_query(query)],
        n_results=k,
        where={"framework": framework} if framework else None,
    )
    return [
        {"id": i, "text": d, "framework": m["framework"], "source": m["source"],
         "page": m["page"], "score": round(1 - dist, 3)}
        for i, d, m, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


def index_size() -> int:
    try:
        return _col().count()
    except Exception:
        return 0
