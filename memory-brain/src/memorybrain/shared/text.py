"""SHARED helpers for tokenizing and token estimation. Used by storage, intelligence, retrieval."""
from __future__ import annotations

import re

STOPWORDS = {
    "a", "an", "the", "for", "we", "is", "are", "to", "of", "and", "in", "on",
    "it", "this", "that", "with", "be", "as", "at", "by", "i", "you", "our",
}


def normalize(text: str) -> str:
    return " ".join(text.lower().split())


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return [w for w in words if w not in STOPWORDS and (len(w) > 1 or w.isdigit())]


def keyword_set(text: str) -> set[str]:
    return set(tokenize(text))


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def estimate_tokens(text: str) -> int:
    """Rough estimate (about 4 characters per token). Replace with a real tokenizer if needed."""
    return max(1, len(text) // 4)
