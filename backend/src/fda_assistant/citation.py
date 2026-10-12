"""Citation verification: ensure every [n] in the answer maps to a passage."""

from __future__ import annotations

import re

from .models import RetrievedPassage

_CITATION_RE = re.compile(r"\[(\d+)\]")


def extract_cited_ids(text: str) -> set[str]:
    """Return set of citation numbers found in text."""
    return set(_CITATION_RE.findall(text))


def verify_citations(
    answer: str,
    passages: list[RetrievedPassage],
) -> tuple[bool, list[RetrievedPassage]]:
    """Return (all_valid, cited_passages_in_order).

    all_valid is False if the answer cites a passage number that does not exist.
    cited_passages_in_order lists the passages actually cited, cited ones first.
    """
    valid_ids = {p.passage_id for p in passages}
    cited_ids = extract_cited_ids(answer)

    # Any citation that refers to a non-existent passage is invalid
    invalid = cited_ids - valid_ids
    all_valid = len(invalid) == 0

    # Cited passages go first, then the rest
    cited_passages = [p for p in passages if p.passage_id in cited_ids]
    return all_valid, cited_passages
