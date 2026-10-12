"""Shared data models (plain dataclasses, no external dependencies)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RetrievedPassage:
    """A single chunk returned by the Bedrock Knowledge Base."""

    passage_id: str
    text: str
    score: float
    source_uri: str
    source_title: str
    page_number: int | None


@dataclass
class AnswerResult:
    """What the pipeline returns to the Lambda handler."""

    answer: str
    sources: list[RetrievedPassage]
    refused: bool
    refusal_reason: str
    input_tokens: int
    output_tokens: int
    retrieval_count: int
    retrieval_above_threshold: int


@dataclass
class LogEntry:
    """Written as JSON to S3 for every request."""

    request_id: str
    hashed_user_id: str
    question_hash: str
    refused: bool
    refusal_reason: str
    retrieval_count: int
    retrieval_above_threshold: int
    input_tokens: int
    output_tokens: int
    top_k: int
    score_threshold: float
    source_uris: list[str] = field(default_factory=list)
    feedback: str | None = None
