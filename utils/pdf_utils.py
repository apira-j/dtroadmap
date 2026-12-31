"""PDF text extraction and cleaning shared by ingestion and business-input parsing."""
import io
import re
from pathlib import Path
from typing import List, Union

from pypdf import PdfReader


def clean_text(text: str) -> str:
    text = text.replace("­", "")                  # soft hyphens
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)       # words hyphenated across lines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(source: Union[str, Path, bytes]) -> List[str]:
    """Return the cleaned text of each page. `source` is a path or raw PDF bytes."""
    reader = PdfReader(io.BytesIO(source) if isinstance(source, bytes) else str(source))
    return [clean_text(p.extract_text() or "") for p in reader.pages]


def extract_text(source: Union[str, Path, bytes]) -> str:
    return "\n\n".join(p for p in extract_pages(source) if p)
