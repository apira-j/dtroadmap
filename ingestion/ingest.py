"""Build the vector index ONCE: load framework PDFs -> clean -> chunk -> embed -> persist to Chroma.

Run:  python -m ingestion.ingest            (skips if the index already exists)
      python -m ingestion.ingest --rebuild  (force rebuild)
"""
import argparse

import chromadb

import config
from ingestion.chunking import chunk_pages
from retrieval.embeddings import embed_documents
from utils.pdf_utils import extract_pages


def get_collection(client=None):
    client = client or chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    return client.get_or_create_collection(config.COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def build_index(rebuild: bool = False) -> int:
    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    if rebuild:
        try:
            client.delete_collection(config.COLLECTION_NAME)
        except Exception:
            pass
    col = get_collection(client)
    if col.count() > 0:
        print(f"Index already exists ({col.count()} chunks). Use --rebuild to recreate.")
        return col.count()

    ids, docs, metas = [], [], []
    for fname, framework in config.FRAMEWORK_FILES.items():
        path = config.FRAMEWORK_DIR / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing corpus file: {path}")
        chunks = chunk_pages(extract_pages(path), config.CHUNK_WORDS, config.CHUNK_OVERLAP_WORDS)
        print(f"{framework:7s} {fname}: {len(chunks)} chunks")
        for i, ch in enumerate(chunks):
            ids.append(f"{framework}-{i:03d}")
            docs.append(ch["text"])
            metas.append({"framework": framework, "source": fname, "page": ch["page"]})

    col.add(ids=ids, documents=docs, metadatas=metas, embeddings=embed_documents(docs))
    print(f"Indexed {len(ids)} chunks into {config.CHROMA_DIR}")
    return len(ids)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    build_index(ap.parse_args().rebuild)
