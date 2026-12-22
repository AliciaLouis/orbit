
"""OWNER: Member 3. Score importance and confidence."""

from __future__ import annotations

import re

from ....shared.types import Category, SourceKind

_IMPORTANCE = {
    Category.DECISION: 0.8,
    Category.GOTCHA: 0.8,
    Category.PREFERENCE: 0.7,
    Category.TASK: 0.6,
    Category.FACT: 0.5,
    Category.OTHER: 0.3,
}

_CONFIDENCE = {
    SourceKind.USER_MESSAGE: 0.9,
    SourceKind.AGENT_NOTE: 0.7,
    SourceKind.EXTERNAL: 0.4,
}

_UNCERTAINTY_PATTERN = re.compile(
    r"\b(might|maybe|could|possibly|perhaps|probably|uncertain|considering)\b"
    r"|\b(?-i:may)\b|\bnot sure\b|\bthinking about\b",
    re.IGNORECASE,
)


def score_importance(category: Category) -> float:
    return _IMPORTANCE[category]


def score_confidence(source_kind: SourceKind, text: str = "") -> float:
    confidence = _CONFIDENCE[source_kind]

    if _UNCERTAINTY_PATTERN.search(text):
        confidence -= 0.25

    return max(0.0, min(1.0, confidence))
