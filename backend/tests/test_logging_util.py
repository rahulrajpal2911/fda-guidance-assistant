"""Tests for logging_util.py."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

from fda_assistant.logging_util import build_log_entry, hash_value, write_log
from fda_assistant.models import AnswerResult, LogEntry, RetrievedPassage


def _make_result(refused: bool = False) -> AnswerResult:
    passage = RetrievedPassage(
        passage_id="1",
        text="text",
        score=0.9,
        source_uri="s3://b/f.pdf",
        source_title="Doc",
        page_number=1,
    )
    return AnswerResult(
        answer="Some answer [1]",
        sources=[passage] if not refused else [],
        refused=refused,
        refusal_reason="" if not refused else "no_relevant_passages",
        input_tokens=100,
        output_tokens=50,
        retrieval_count=5,
        retrieval_above_threshold=1 if not refused else 0,
    )


def test_hash_value_is_deterministic():
    assert hash_value("user123") == hash_value("user123")


def test_hash_value_different_inputs_differ():
    assert hash_value("user1") != hash_value("user2")


def test_hash_value_returns_hex_string():
    h = hash_value("test")
    assert all(c in "0123456789abcdef" for c in h)
    assert len(h) == 64


def test_build_log_entry_refused():
    result = _make_result(refused=True)
    entry = build_log_entry("req-1", "user-abc", "question text", result, 5, 0.4)
    assert entry.refused is True
    assert entry.refusal_reason == "no_relevant_passages"
    assert entry.top_k == 5


def test_build_log_entry_not_refused():
    result = _make_result(refused=False)
    entry = build_log_entry("req-1", "user-abc", "question text", result, 3, 0.4)
    assert entry.refused is False
    assert len(entry.source_uris) == 1


def test_write_log_skips_when_no_bucket():
    s3 = MagicMock()
    entry = LogEntry(
        request_id="r1", hashed_user_id="h1", question_hash="q1",
        refused=False, refusal_reason="", retrieval_count=1,
        retrieval_above_threshold=1, input_tokens=10, output_tokens=5,
        top_k=5, score_threshold=0.4,
    )
    write_log(s3, "", "logs/", entry)
    s3.put_object.assert_not_called()


def test_write_log_calls_put_object():
    s3 = MagicMock()
    entry = LogEntry(
        request_id="r1", hashed_user_id="h1", question_hash="q1",
        refused=False, refusal_reason="", retrieval_count=1,
        retrieval_above_threshold=1, input_tokens=10, output_tokens=5,
        top_k=5, score_threshold=0.4,
    )
    ts = datetime(2026, 12, 20, 10, 0, 0, tzinfo=UTC)
    write_log(s3, "my-bucket", "logs/", entry, timestamp=ts)
    s3.put_object.assert_called_once()
    call_kwargs = s3.put_object.call_args[1]
    assert call_kwargs["Bucket"] == "my-bucket"
    assert "2026/12/20" in call_kwargs["Key"]


def test_write_log_s3_error_does_not_raise():
    s3 = MagicMock()
    s3.put_object.side_effect = Exception("S3 error")
    entry = LogEntry(
        request_id="r1", hashed_user_id="h1", question_hash="q1",
        refused=False, refusal_reason="", retrieval_count=1,
        retrieval_above_threshold=1, input_tokens=10, output_tokens=5,
        top_k=5, score_threshold=0.4,
    )
    # Must not raise
    write_log(s3, "bucket", "logs/", entry)
