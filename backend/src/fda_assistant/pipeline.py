"""End-to-end answer pipeline."""

from __future__ import annotations

import logging
from typing import Any

from .citation import verify_citations
from .config import Config
from .models import AnswerResult
from .prompt import build_messages
from .retrieval import retrieve
from .validation import ValidationError, validate_question

logger = logging.getLogger(__name__)

_REFUSAL_INSUFFICIENT = (
    "I could not find relevant information in the FDA guidance documents "
    "to answer your question. Please rephrase or ask about a different topic."
)
_REFUSAL_OUT_OF_SCOPE = (
    "Your question appears to be outside the scope of FDA pharmaceutical "
    "guidance. I can only answer questions about FDA drug manufacturing "
    "regulations, quality systems, and related compliance topics."
)
_REFUSAL_BAD_CITATIONS = (
    "I was unable to produce a properly cited answer. Please try again."
)
_REFUSAL_MODEL_SIGNAL = (
    "The retrieved passages do not contain enough information to answer "
    "your question. Please try a more specific question."
)


def run(
    question_raw: str,
    bedrock_agent_client: Any,
    bedrock_client: Any,
    config: Config,
) -> AnswerResult:
    """Run the full RAG pipeline and return an AnswerResult."""

    # 1. Validate input
    try:
        question = validate_question(question_raw, config.max_question_chars)
    except ValidationError as exc:
        return AnswerResult(
            answer=_REFUSAL_OUT_OF_SCOPE,
            sources=[],
            refused=True,
            refusal_reason=f"validation_error: {exc}",
            input_tokens=0,
            output_tokens=0,
            retrieval_count=0,
            retrieval_above_threshold=0,
        )

    # 2. Retrieve
    if not config.kb_id:
        logger.warning("KNOWLEDGE_BASE_ID not set; returning refusal")
        return AnswerResult(
            answer=_REFUSAL_INSUFFICIENT,
            sources=[],
            refused=True,
            refusal_reason="kb_not_configured",
            input_tokens=0,
            output_tokens=0,
            retrieval_count=0,
            retrieval_above_threshold=0,
        )

    passages, total_retrieved = retrieve(
        client=bedrock_agent_client,
        knowledge_base_id=config.kb_id,
        query=question,
        top_k=config.top_k,
        score_threshold=config.score_threshold,
    )

    # 3. Refuse without calling the model if nothing relevant
    if not passages:
        return AnswerResult(
            answer=_REFUSAL_INSUFFICIENT,
            sources=[],
            refused=True,
            refusal_reason="no_relevant_passages",
            input_tokens=0,
            output_tokens=0,
            retrieval_count=total_retrieved,
            retrieval_above_threshold=0,
        )

    # 4. Build the prompt and call the model
    system_prompt, messages = build_messages(question, passages)

    response: dict[str, Any] = bedrock_client.converse(
        modelId=config.claude_model_id,
        system=[{"text": system_prompt}],
        messages=messages,
        inferenceConfig={
            "maxTokens": config.max_answer_tokens,
            "temperature": 0.0,
        },
    )

    output_message = response["output"]["message"]
    answer_text: str = output_message["content"][0]["text"].strip()
    usage: dict[str, int] = response.get("usage", {})
    input_tokens: int = usage.get("inputTokens", 0)
    output_tokens: int = usage.get("outputTokens", 0)

    # 5. Handle model refusal signals
    if answer_text == "INSUFFICIENT_CONTEXT":
        return AnswerResult(
            answer=_REFUSAL_MODEL_SIGNAL,
            sources=[],
            refused=True,
            refusal_reason="model_insufficient_context",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            retrieval_count=total_retrieved,
            retrieval_above_threshold=len(passages),
        )

    if answer_text == "OUT_OF_SCOPE":
        return AnswerResult(
            answer=_REFUSAL_OUT_OF_SCOPE,
            sources=[],
            refused=True,
            refusal_reason="model_out_of_scope",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            retrieval_count=total_retrieved,
            retrieval_above_threshold=len(passages),
        )

    # 6. Verify citations
    all_valid, cited_passages = verify_citations(answer_text, passages)
    if not all_valid or not cited_passages:
        return AnswerResult(
            answer=_REFUSAL_BAD_CITATIONS,
            sources=[],
            refused=True,
            refusal_reason="citation_verification_failed",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            retrieval_count=total_retrieved,
            retrieval_above_threshold=len(passages),
        )

    return AnswerResult(
        answer=answer_text,
        sources=cited_passages,
        refused=False,
        refusal_reason="",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        retrieval_count=total_retrieved,
        retrieval_above_threshold=len(passages),
    )
