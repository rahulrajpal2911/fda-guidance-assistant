"""Tests for retrieval.py."""

from __future__ import annotations

from unittest.mock import MagicMock

from fda_assistant.retrieval import retrieve


def _make_client(results: list[dict]) -> MagicMock:
    client = MagicMock()
    client.retrieve.return_value = {"retrievalResults": results}
    return client


def _item(score: float, text: str = "text", uri: str = "s3://b/f.pdf", page: int | None = 1) -> dict:
    metadata: dict = {"x-amz-bedrock-kb-source-uri": uri}
    if page is not None:
        metadata["x-amz-bedrock-kb-document-page-number"] = page
    return {
        "score": score,
        "content": {"text": text},
        "location": {"s3Location": {"uri": uri}},
        "metadata": metadata,
    }



def test_returns_passages_above_threshold():
    client = _make_client([_item(0.9), _item(0.3)])
    passages, total = retrieve(client, "kb-123", "query", top_k=5, score_threshold=0.4)
    assert total == 2
    assert len(passages) == 1
    assert passages[0].score == 0.9


def test_all_below_threshold_returns_empty():
    client = _make_client([_item(0.1), _item(0.2)])
    passages, total = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages == []
    assert total == 2


def test_all_above_threshold():
    client = _make_client([_item(0.8), _item(0.9)])
    passages, total = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert len(passages) == 2


def test_passage_ids_are_strings_1_indexed():
    client = _make_client([_item(0.9)])
    passages, _ = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages[0].passage_id == "1"


def test_page_number_extracted():
    client = _make_client([_item(0.9, page=5)])
    passages, _ = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages[0].page_number == 5


def test_page_number_missing_is_none():
    client = _make_client([_item(0.9, page=None)])
    passages, _ = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages[0].page_number is None


def test_top_k_passed_to_client():
    client = _make_client([])
    retrieve(client, "kb-456", "q", top_k=3, score_threshold=0.4)
    call_kwargs = client.retrieve.call_args[1]
    cfg = call_kwargs["retrievalConfiguration"]["vectorSearchConfiguration"]
    assert cfg["numberOfResults"] == 3


def test_empty_results():
    client = _make_client([])
    passages, total = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages == []
    assert total == 0


def test_source_uri_in_passage():
    client = _make_client([_item(0.9, uri="s3://my-bucket/data-integrity.pdf")])
    passages, _ = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages[0].source_uri == "s3://my-bucket/data-integrity.pdf"


def test_score_exactly_at_threshold_included():
    client = _make_client([_item(0.4)])
    passages, _ = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert len(passages) == 1


def test_bad_page_value_returns_none():
    """Cover the except branch in _extract_page."""
    from fda_assistant.retrieval import _PAGE_META_KEY
    item = {
        "score": 0.9,
        "content": {"text": "text"},
        "location": {"s3Location": {"uri": "s3://b/f.pdf"}},
        "metadata": {
            "x-amz-bedrock-kb-source-uri": "s3://b/f.pdf",
            _PAGE_META_KEY: "not-a-number",
        },
    }
    client = _make_client([item])
    passages, _ = retrieve(client, "kb-123", "q", top_k=5, score_threshold=0.4)
    assert passages[0].page_number is None
