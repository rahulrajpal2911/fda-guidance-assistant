"""Input validation for the question field."""

from __future__ import annotations

import re
import unicodedata

_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_PROMPT_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(p, re.IGNORECASE)
    for p in [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?previous",
        r"system\s*:\s*you\s+are",
        r"<\s*/?system\s*>",
        r"<\s*/?instructions?\s*>",
        r"\[INST\]",
        r"<<SYS>>",
        r"jailbreak",
        r"dan\s+mode",
    ]
]


class ValidationError(ValueError):
    """Raised when input fails validation."""


def validate_question(text: str, max_chars: int = 1000) -> str:
    """Return the sanitized question or raise ValidationError."""
    if not isinstance(text, str):
        raise ValidationError("Question must be a string")

    # Normalize unicode
    text = unicodedata.normalize("NFC", text)

    # Strip leading/trailing whitespace
    text = text.strip()

    if not text:
        raise ValidationError("Question must not be empty")

    if len(text) > max_chars:
        raise ValidationError(
            f"Question exceeds {max_chars} characters (got {len(text)})"
        )

    # Remove control characters (keep newline \n and tab \t)
    text = _CONTROL_RE.sub("", text)

    # Detect prompt injection attempts
    for pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern.search(text):
            raise ValidationError("Question contains disallowed content")

    return text
