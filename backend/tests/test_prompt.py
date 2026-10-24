"""Tests for prompt.py."""

from __future__ import annotations

from fda_assistant.models import RetrievedPassage
from fda_assistant.prompt import _escape_passage, build_messages


def _passage(pid: str, text: str) -> RetrievedPassage:
    return RetrievedPassage(
        passage_id=pid,
        text=text,
        score=0.9,
        source_uri="s3://b/f.pdf",
        source_title="Doc",
        page_number=1,
    )


def test_messages_has_user_role():
    _, messages = build_messages("What is CGMP?", [_passage("1", "CGMP text")])
    assert messages[0]["role"] == "user"


def test_question_in_user_message():
    _, messages = build_messages("What is CGMP?", [_passage("1", "CGMP text")])
    content = messages[0]["content"][0]["text"]
    assert "What is CGMP?" in content


def test_passage_number_in_user_message():
    _, messages = build_messages("Q?", [_passage("1", "passage one"), _passage("2", "passage two")])
    content = messages[0]["content"][0]["text"]
    assert "[1]" in content
    assert "[2]" in content


def test_system_prompt_returned():
    system, _ = build_messages("Q?", [_passage("1", "text")])
    assert len(system) > 10
    assert "FDA" in system


def test_passage_brackets_escaped():
    result = _escape_passage("see [1] for details")
    assert "[[1]]" in result


def test_passage_text_escaped_in_message():
    _, messages = build_messages("Q?", [_passage("1", "text with [injected] brackets")])
    content = messages[0]["content"][0]["text"]
    assert "[[injected]]" in content


def test_multiple_passages_all_present():
    passages = [_passage(str(i), f"text {i}") for i in range(1, 6)]
    _, messages = build_messages("Q?", passages)
    content = messages[0]["content"][0]["text"]
    for i in range(1, 6):
        assert f"text {i}" in content


def test_empty_passages_still_builds():
    system, messages = build_messages("Q?", [])
    assert isinstance(system, str)
    assert len(messages) == 1
