"""Bedrock Knowledge Base retrieval wrapper."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from .models import RetrievedPassage

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

_PAGE_META_KEY = "x-amz-bedrock-kb-document-page-number"


def _extract_page(metadata: dict[str, Any]) -> int | None:
    raw = metadata.get(_PAGE_META_KEY)
    if raw is None:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def retrieve(
    client: Any,
    knowledge_base_id: str,
    query: str,
    top_k: int,
    score_threshold: float,
) -> tuple[list[RetrievedPassage], int]:
    """Call Bedrock KB and return (passages_above_threshold, total_retrieved)."""
    response: dict[str, Any] = client.retrieve(
        knowledgeBaseId=knowledge_base_id,
        retrievalQuery={"text": query},
        retrievalConfiguration={
            "vectorSearchConfiguration": {"numberOfResults": top_k}
        },
    )

    results: list[dict[str, Any]] = response.get("retrievalResults", [])
    total = len(results)

    passages: list[RetrievedPassage] = []
    for idx, item in enumerate(results):
        score: float = float(item.get("score", 0.0))
        if score < score_threshold:
            continue

        content = item.get("content", {})
        text: str = content.get("text", "")
        location = item.get("location", {})
        s3_location = location.get("s3Location", {})
        uri: str = s3_location.get("uri", "")
        metadata: dict[str, Any] = item.get("metadata", {})
        title: str = str(metadata.get("x-amz-bedrock-kb-source-uri", uri))
        page = _extract_page(metadata)

        passages.append(
            RetrievedPassage(
                passage_id=str(idx + 1),
                text=text,
                score=score,
                source_uri=uri,
                source_title=title,
                page_number=page,
            )
        )

    logger.info(
        "Retrieved %d results, %d above threshold %.2f",
        total,
        len(passages),
        score_threshold,
    )
    return passages, total
