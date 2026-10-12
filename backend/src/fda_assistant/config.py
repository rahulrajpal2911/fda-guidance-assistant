"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os


def _require(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Required environment variable {name!r} is not set")
    return value


class Config:
    """Settings the code reads from the environment, with defaults."""

    # Bedrock
    region: str = os.environ.get("AWS_REGION", "ap-south-1")
    claude_model_id: str = os.environ.get(
        "CLAUDE_MODEL_ID", "in.anthropic.claude-haiku-5-5"
    )
    kb_id: str = os.environ.get("KNOWLEDGE_BASE_ID", "")
    top_k: int = int(os.environ.get("RETRIEVAL_TOP_K", "5"))
    score_threshold: float = float(os.environ.get("SCORE_THRESHOLD", "0.40"))

    # S3 logging
    log_bucket: str = os.environ.get("LOG_BUCKET", "")
    log_prefix: str = os.environ.get("LOG_PREFIX", "logs/")

    # Limits
    max_question_chars: int = int(os.environ.get("MAX_QUESTION_CHARS", "1000"))
    max_answer_tokens: int = int(os.environ.get("MAX_ANSWER_TOKENS", "1024"))
    lambda_timeout_s: int = int(os.environ.get("LAMBDA_TIMEOUT_S", "25"))
