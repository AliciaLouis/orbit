
"""Decide whether a fact should be stored, updated, skipped or reviewed."""

from __future__ import annotations

import re

from .scoring_service import _UNCERTAINTY_PATTERN
from ....shared.types import DecisionAction, Memory, SourceKind


_QUESTION_PATTERN = re.compile(
    r"\b(should|would|could|can|do|does|is|are|what|how|why|when|where)\b"
    r".*\?",
    re.IGNORECASE,
)

_SMALL_TALK_PATTERNS = [
    r"\bthe weather is nice\b",
    r"\bhow are you\b",
    r"\bwhat a nice day\b",
    r"\bi am feeling (?:good|great|fine)\b",
]

# Temporary everyday activities are not useful long-term memories.
_LOW_VALUE_PATTERNS = [
    r"\bi had (?:coffee|tea|breakfast|lunch|dinner)\b",
    r"\bi (?:drank|ate) .*\b(?:today|this morning|yesterday)\b",
        r"\bi (?:ate|had|drank) (?:my )?(?:breakfast|lunch|dinner|coffee|tea)\b",
]


def decide(
    source_kind: SourceKind,
    duplicate: Memory | None,
    contradiction: Memory | None,
    text: str = "",
) -> tuple[DecisionAction, str]:

    # Exact or near duplicates should never be stored again.
    if duplicate:
        return DecisionAction.SKIP, f"duplicate of memory {duplicate.id}"

    cleaned = text.strip()

    # Questions are not confirmed decisions.
    if _QUESTION_PATTERN.search(cleaned):
        return DecisionAction.ASK_USER, "question needs confirmation"

    # Avoid saving obvious conversational small talk.
    if any(
        re.search(pattern, cleaned, re.IGNORECASE)
        for pattern in _SMALL_TALK_PATTERNS
    ):
        return DecisionAction.SKIP, "low-value conversational statement"

    # Skip temporary everyday activities.
    if any(
        re.search(pattern, cleaned, re.IGNORECASE)
        for pattern in _LOW_VALUE_PATTERNS
    ):
        return DecisionAction.SKIP, "temporary low-value activity"

    # Uncertain statements need confirmation.
    if _UNCERTAINTY_PATTERN.search(cleaned):
        return DecisionAction.ASK_USER, "uncertain statement; needs confirmation"

    # External information needs approval unless already a duplicate.
    if source_kind == SourceKind.EXTERNAL:
        return DecisionAction.ASK_USER, "came from an untrusted source; needs approval"

    # A conflicting fact replaces the older one.
    if contradiction:
        return DecisionAction.UPDATE, f"replaces older memory {contradiction.id}"

    return DecisionAction.STORE, "new fact"
