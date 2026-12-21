"""OWNER: Member 3. Importance and confidence.

STUB: fixed numbers by category and source trust.
TODO: lower confidence for vague wording, raise it when the user confirms, add decay over time.
"""
from __future__ import annotations

from ....shared.types import Category, SourceKind

_IMPORTANCE = {Category.DECISION: 0.8, Category.GOTCHA: 0.8, Category.PREFERENCE: 0.7,
               Category.TASK: 0.6, Category.FACT: 0.5, Category.OTHER: 0.3}
_CONFIDENCE = {SourceKind.USER_MESSAGE: 0.9, SourceKind.AGENT_NOTE: 0.7, SourceKind.EXTERNAL: 0.4}


def score_importance(category: Category) -> float:
    return _IMPORTANCE[category]


def score_confidence(source_kind: SourceKind) -> float:
    return _CONFIDENCE[source_kind]
