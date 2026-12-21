"""OWNER: Member 3. Find a memory that already says the same thing.

STUB: word-overlap (Jaccard). TODO: embeddings or an LLM check for paraphrases.
"""
from __future__ import annotations

from ....shared.text import jaccard, keyword_set
from ....shared.types import Memory

DUPLICATE_THRESHOLD = 0.85


def find_duplicate(text: str, existing: list[Memory]) -> Memory | None:
    words = keyword_set(text)
    for memory in existing:
        if jaccard(words, keyword_set(memory.text)) >= DUPLICATE_THRESHOLD:
            return memory
    return None
