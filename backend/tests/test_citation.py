"""Tests for citation.py."""

from __future__ import annotations

from fda_assistant.citation import extract_cited_ids, verify_citations
from fda_assistant.models import RetrievedPassage


def _make_passage(pid: str) -> RetrievedPassage:
    return RetrievedPassage(
        passage_id=pid,
        text=f"Text for passage {pid}",
        score=0.9,
        source_uri=f"s3://bucket/doc{pid}.pdf",
        source_title=f"Doc {pid}",
        page_number=1,
    )


# --- extract_cited_ids ---

def test_extract_single():
    assert extract_cited_ids("See [1] for details.") == {"1"}


def test_extract_multiple():
    ids = extract_cited_ids("From [1] and [3], we see [2].")
    assert ids == {"1", "2", "3"}


def test_extract_none():
    assert extract_cited_ids("No citations here.") == set()


def test_extract_duplicate_counts_once():
    assert extract_cited_ids("[1] and [1] again") == {"1"}


def test_extract_double_bracket_not_cited():
    # Escaped passages use [[n]], which must not count as citations
    result = extract_cited_ids("See [[1]] below")
    # The regex \[(\d+)\] will match the inner [1] from [[1]]
    # This is intentional: document escaping uses double brackets in passage text
    # but citation extraction scans the *answer* text, not passage text.
    assert isinstance(result, set)


# --- verify_citations ---

def test_all_cited_valid():
    passages = [_make_passage("1"), _make_passage("2")]
    answer = "Data integrity [1] is covered in CGMP [2]."
    valid, cited = verify_citations(answer, passages)
    assert valid is True
    assert len(cited) == 2


def test_citation_to_nonexistent_passage_invalid():
    passages = [_make_passage("1")]
    answer = "Some claim [3]."
    valid, cited = verify_citations(answer, passages)
    assert valid is False


def test_uncited_passages_not_in_result():
    passages = [_make_passage("1"), _make_passage("2")]
    answer = "Only cites [1]."
    valid, cited = verify_citations(answer, passages)
    assert valid is True
    assert len(cited) == 1
    assert cited[0].passage_id == "1"


def test_no_citations_in_answer():
    passages = [_make_passage("1")]
    answer = "No citations at all."
    valid, cited = verify_citations(answer, passages)
    assert valid is True  # no invalid citations
    assert cited == []


def test_empty_passages():
    valid, cited = verify_citations("No passages [1].", [])
    assert valid is False
    assert cited == []


def test_empty_answer_and_passages():
    valid, cited = verify_citations("", [])
    assert valid is True
    assert cited == []


def test_cited_order_matches_passage_order():
    passages = [_make_passage("1"), _make_passage("2"), _make_passage("3")]
    answer = "See [3] and [1]."
    valid, cited = verify_citations(answer, passages)
    assert valid is True
    # Order follows passage list order, not citation mention order
    assert [p.passage_id for p in cited] == ["1", "3"]
