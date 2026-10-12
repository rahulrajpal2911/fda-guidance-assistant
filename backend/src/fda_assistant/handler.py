"""AWS Lambda entry point for the question API."""

from __future__ import annotations

import json
import logging
import os
import uuid
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from .config import Config
from .logging_util import build_log_entry, write_log
from .pipeline import run

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Clients are created once per container and reused on warm starts
_config = Config()
_bedrock_agent = boto3.client(
    "bedrock-agent-runtime", region_name=_config.region
)
_bedrock = boto3.client("bedrock-runtime", region_name=_config.region)
_s3 = boto3.client("s3", region_name=_config.region)


def _cors_headers() -> dict[str, str]:
    return {
        "Access-Control-Allow-Origin": os.environ.get("ALLOWED_ORIGIN", "*"),
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Content-Type": "application/json",
    }


def _response(status: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": _cors_headers(),
        "body": json.dumps(body),
    }


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Main Lambda entry point."""
    request_id = getattr(context, "aws_request_id", str(uuid.uuid4()))

    # Browser CORS pre-flight request
    if event.get("httpMethod") == "OPTIONS":
        return _response(200, {})

    # Parse body
    try:
        body: dict[str, Any] = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return _response(400, {"error": "Request body must be valid JSON"})

    question_raw: str = body.get("question", "")
    feedback: str | None = body.get("feedback")  # optional field

    # The Cognito authorizer puts the user claims in requestContext
    request_context: dict[str, Any] = event.get("requestContext", {})
    authorizer: dict[str, Any] = request_context.get("authorizer", {})
    claims: dict[str, Any] = authorizer.get("claims", {})
    user_id: str = claims.get("sub", "anonymous")

    # Run pipeline. An AWS failure (for example, model access denied) becomes a
    # JSON 503 with CORS headers instead of an unhandled error, which API
    # Gateway would turn into a bare 502 the browser cannot read.
    try:
        result = run(
            question_raw=question_raw,
            bedrock_agent_client=_bedrock_agent,
            bedrock_client=_bedrock,
            config=_config,
        )
    except (ClientError, BotoCoreError) as exc:
        code = (
            exc.response.get("Error", {}).get("Code", "Unknown")
            if isinstance(exc, ClientError)
            else type(exc).__name__
        )
        logger.error("Pipeline AWS error %s for request %s: %s", code, request_id, exc)
        return _response(
            503,
            {
                "error": "The assistant is temporarily unavailable. Please try again later.",
                "code": code,
            },
        )

    # Log to S3; a failed write must not fail the request
    entry = build_log_entry(
        request_id=request_id,
        user_id=user_id,
        question=question_raw,
        result=result,
        top_k=_config.top_k,
        score_threshold=_config.score_threshold,
        feedback=feedback,
    )
    write_log(_s3, _config.log_bucket, _config.log_prefix, entry)

    # Response
    sources_payload = [
        {
            "title": s.source_title,
            "uri": s.source_uri,
            "page": s.page_number,
            "score": round(s.score, 4),
        }
        for s in result.sources
    ]

    return _response(
        200,
        {
            "answer": result.answer,
            "refused": result.refused,
            "sources": sources_payload,
            "usage": {
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
            },
        },
    )
