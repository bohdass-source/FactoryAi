import pytest

from app.ai.document_pipeline import chunk_pages, clean_text


def test_clean_text_normalizes_whitespace() -> None:
    assert clean_text(" Motor\n\n temperature  is high ") == "Motor temperature is high"


def test_chunk_pages_keeps_page_metadata_and_overlap_contract() -> None:
    chunks = chunk_pages([(3, "abcdefghij")], chunk_size=6, overlap=2)

    assert chunks[0] == {"page": 3, "chunk_index": 0, "text": "abcdef"}
    assert chunks[1]["page"] == 3
    assert chunks[1]["text"] == "efghij"


def test_chunk_size_must_exceed_overlap() -> None:
    with pytest.raises(ValueError):
        chunk_pages([(1, "text")], chunk_size=10, overlap=10)
