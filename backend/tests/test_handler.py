"""Tests for handler.py, using mocked AWS clients."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# Patch boto3 before importing handler so no real AWS calls occur
import pytest


def _make_context(request_id: str = "req-123") -> SimpleNamespace:
    return SimpleNamespace(aws_request_id=request_id)


def _make_event(
    method: str = "POST",
    body: dict | None = None,
    sub: str = "user-sub-abc",
) -> dict:
    return {
        "httpMethod": method,
        "body": json.dumps(body or {}),
        "requestContext": {
            "authorizer": {"claims": {"sub": sub}}
        },
    }


def _mock_pipeline_result(refused: bool = False) -> MagicMock:
    from fda_assistant.models import AnswerResult, RetrievedPassage
    passage = RetrievedPassage(
        passage_id="1",
        text="text",
        score=0.9,
        source_uri="s3://b/f.pdf",
        source_title="Doc",
        page_number=2,
    )
    return AnswerResult(
        answer="Some answer [1]" if not refused else "Insufficient context.",
        sources=[passage] if not refused else [],
        refused=refused,
        refusal_reason="" if not refused else "no_relevant_passages",
        input_tokens=100,
        output_tokens=50,
        retrieval_count=5,
        retrieval_above_threshold=1 if not refused else 0,
    )


@pytest.fixture(autouse=True)
def patch_clients():
    """Patch boto3 client so handler module-level initialization doesn't call AWS."""
    with patch("boto3.client") as mock_client:
        mock_client.return_value = MagicMock()
        # Re-import handler fresh with patched boto3
        import fda_assistant.handler as h
        h._bedrock_agent = MagicMock()
        h._bedrock = MagicMock()
        h._s3 = MagicMock()
        yield h


def test_options_returns_200(patch_clients):
    h = patch_clients
    event = {"httpMethod": "OPTIONS", "body": None, "requestContext": {}}
    resp = h.lambda_handler(event, _make_context())
    assert resp["statusCode"] == 200


def test_bad_json_returns_400(patch_clients):
    h = patch_clients
    event = {"httpMethod": "POST", "body": "not json", "requestContext": {}}
    resp = h.lambda_handler(event, _make_context())
    assert resp["statusCode"] == 400
    body = json.loads(resp["body"])
    assert "error" in body


def test_success_response_shape(patch_clients):
    h = patch_clients
    with patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()), patch("fda_assistant.handler.write_log"):
        resp = h.lambda_handler(_make_event(body={"question": "What is CGMP?"}), _make_context())
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert "answer" in body
    assert "sources" in body
    assert "refused" in body
    assert "usage" in body


def test_refused_response(patch_clients):
    h = patch_clients
    with patch("fda_assistant.handler.run", return_value=_mock_pipeline_result(refused=True)), patch("fda_assistant.handler.write_log"):
        resp = h.lambda_handler(_make_event(body={"question": "Who won the World Cup?"}), _make_context())
    body = json.loads(resp["body"])
    assert body["refused"] is True


def test_cors_headers_present(patch_clients):
    h = patch_clients
    with patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()), patch("fda_assistant.handler.write_log"):
        resp = h.lambda_handler(_make_event(body={"question": "Q?"}), _make_context())
    assert "Access-Control-Allow-Origin" in resp["headers"]


def test_sources_shape(patch_clients):
    h = patch_clients
    with patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()), patch("fda_assistant.handler.write_log"):
        resp = h.lambda_handler(_make_event(body={"question": "Q?"}), _make_context())
    sources = json.loads(resp["body"])["sources"]
    assert len(sources) == 1
    assert "title" in sources[0]
    assert "score" in sources[0]


def test_empty_body_handled(patch_clients):
    h = patch_clients
    event = {"httpMethod": "POST", "body": None, "requestContext": {}}
    with patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()), patch("fda_assistant.handler.write_log"):
        resp = h.lambda_handler(event, _make_context())
    assert resp["statusCode"] == 200


def test_anonymous_user_when_no_claims(patch_clients):
    h = patch_clients
    event = {
        "httpMethod": "POST",
        "body": json.dumps({"question": "Q?"}),
        "requestContext": {},
    }
    with (
        patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()),
        patch("fda_assistant.handler.build_log_entry") as mock_log_entry,
        patch("fda_assistant.handler.write_log"),
    ):
        h.lambda_handler(event, _make_context())
    # user_id should be "anonymous" when claims are absent
    call_kwargs = mock_log_entry.call_args[1]
    assert call_kwargs["user_id"] == "anonymous"


def test_feedback_passed_to_log(patch_clients):
    h = patch_clients
    with (
        patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()),
        patch("fda_assistant.handler.build_log_entry") as mock_log_entry,
        patch("fda_assistant.handler.write_log"),
    ):
        h.lambda_handler(
            _make_event(body={"question": "Q?", "feedback": "helpful"}),
            _make_context(),
        )
    call_kwargs = mock_log_entry.call_args[1]
    assert call_kwargs["feedback"] == "helpful"


def test_usage_in_response(patch_clients):
    h = patch_clients
    with patch("fda_assistant.handler.run", return_value=_mock_pipeline_result()), patch("fda_assistant.handler.write_log"):
        resp = h.lambda_handler(_make_event(body={"question": "Q?"}), _make_context())
    usage = json.loads(resp["body"])["usage"]
    assert usage["input_tokens"] == 100
    assert usage["output_tokens"] == 50


def test_aws_client_error_returns_503(patch_clients):
    from botocore.exceptions import ClientError
    h = patch_clients
    err = ClientError({"Error": {"Code": "AccessDeniedException", "Message": "denied"}}, "Converse")
    with patch("fda_assistant.handler.run", side_effect=err):
        resp = h.lambda_handler(_make_event(body={"question": "What is CGMP?"}), _make_context())
    assert resp["statusCode"] == 503
    body = json.loads(resp["body"])
    assert body["code"] == "AccessDeniedException"
    assert "Access-Control-Allow-Origin" in resp["headers"]


def test_botocore_error_returns_503(patch_clients):
    from botocore.exceptions import EndpointConnectionError
    h = patch_clients
    err = EndpointConnectionError(endpoint_url="https://example")
    with patch("fda_assistant.handler.run", side_effect=err):
        resp = h.lambda_handler(_make_event(body={"question": "What is CGMP?"}), _make_context())
    assert resp["statusCode"] == 503
    assert json.loads(resp["body"])["code"] == "EndpointConnectionError"
