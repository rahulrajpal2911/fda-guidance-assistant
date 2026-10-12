"""Utilities for hashing identifiers and writing JSON logs to S3."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from .models import LogEntry

logger = logging.getLogger(__name__)


def hash_value(value: str) -> str:
    """Return a SHA-256 hex digest of value (no salt, so the same user always gets the same hash)."""
    return hashlib.sha256(value.encode()).hexdigest()


def build_log_entry(
    request_id: str,
    user_id: str,
    question: str,
    result: Any,
    top_k: int,
    score_threshold: float,
    feedback: str | None = None,
) -> LogEntry:
    from .models import AnswerResult  # local import to avoid circular

    r: AnswerResult = result
    return LogEntry(
        request_id=request_id,
        hashed_user_id=hash_value(user_id),
        question_hash=hash_value(question),
        refused=r.refused,
        refusal_reason=r.refusal_reason,
        retrieval_count=r.retrieval_count,
        retrieval_above_threshold=r.retrieval_above_threshold,
        input_tokens=r.input_tokens,
        output_tokens=r.output_tokens,
        top_k=top_k,
        score_threshold=score_threshold,
        source_uris=[s.source_uri for s in r.sources],
        feedback=feedback,
    )


def write_log(
    s3_client: Any,
    bucket: str,
    prefix: str,
    entry: LogEntry,
    timestamp: datetime | None = None,
) -> None:
    """Write a log entry as a JSON object to S3."""
    if not bucket:
        logger.debug("LOG_BUCKET not set; skipping S3 log write")
        return

    ts = timestamp or datetime.now(UTC)
    key = (
        f"{prefix.rstrip('/')}/"
        f"{ts.strftime('%Y/%m/%d')}/"
        f"{entry.request_id}.json"
    )
    body = json.dumps(asdict(entry), default=str).encode()
    try:
        s3_client.put_object(
            Bucket=bucket,
            Key=key,
            Body=body,
            ContentType="application/json",
            ServerSideEncryption="AES256",
        )
    except Exception as exc:  # noqa: BLE001
        # A failed log write should never break the answer
        logger.error("Failed to write log to s3://%s/%s: %s", bucket, key, exc)
