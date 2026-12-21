"""OWNER: Member 3. Find an existing memory that the new fact contradicts.

STUB: same category (decision/preference) + moderate word overlap => treat as a replacement.
This is the weakest part on purpose; it is the most valuable thing to improve.
TODO (Member 3): split each fact into subject + attribute + value ("auth" / "login" / "JWT"),
then flag the same subject with a different value. Optionally confirm with an LLM.
"""
from __future__ import annotations

from ....shared.text import jaccard, keyword_set
from ....shared.types import Category, ExtractedFact, Memory

CONTRADICTION_THRESHOLD = 0.3
_CATEGORIES = {Category.DECISION, Category.PREFERENCE}


def find_contradiction(fact: ExtractedFact, existing: list[Memory]) -> Memory | None:
    if fact.category not in _CATEGORIES:
        return None
    words = keyword_set(fact.text)
    best, best_score = None, 0.0
    for memory in existing:
        if memory.category not in _CATEGORIES:
            continue
        score = jaccard(words, keyword_set(memory.text))
        if score >= CONTRADICTION_THRESHOLD and score > best_score:
            best, best_score = memory, score
    return best
