"""Paragraph-aware chunking with word overlap. Each chunk keeps its source page for citations."""
from typing import Dict, List


def chunk_pages(pages: List[str], chunk_words: int, overlap_words: int) -> List[Dict]:
    """Pack paragraphs into chunks of ~chunk_words, carrying `overlap_words` into the next chunk.

    Returns [{"text": str, "page": int (1-based start page)}].
    """
    chunks: List[Dict] = []
    buf: List[str] = []
    buf_page = 1

    def flush():
        if buf:
            chunks.append({"text": " ".join(buf), "page": buf_page})

    for page_no, page in enumerate(pages, start=1):
        for para in page.split("\n\n"):
            words = para.split()
            if not words:
                continue
            if not buf:
                buf_page = page_no
            # very long paragraph: split it directly
            while len(buf) + len(words) > chunk_words:
                space = chunk_words - len(buf)
                buf.extend(words[:space])
                words = words[space:]
                flush()
                buf = buf[-overlap_words:] if overlap_words else []
                buf_page = page_no
            buf.extend(words)
    flush()
    # drop tiny trailing fragments that are only overlap
    return [c for c in chunks if len(c["text"].split()) > 30]
