import re
from pathlib import Path

from pypdf import PdfReader


def extract_pages(path: str | Path) -> list[tuple[int, str]]:
    reader = PdfReader(str(path))
    return [(index + 1, page.extract_text() or "") for index, page in enumerate(reader.pages)]


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def chunk_pages(pages: list[tuple[int, str]], chunk_size: int = 1000, overlap: int = 150) -> list[dict[str, int | str]]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")
    chunks: list[dict[str, int | str]] = []
    step = chunk_size - overlap
    for page, raw_text in pages:
        text = clean_text(raw_text)
        for index, start in enumerate(range(0, len(text), step)):
            piece = text[start : start + chunk_size]
            if piece:
                chunks.append({"page": page, "chunk_index": index, "text": piece})
    return chunks
