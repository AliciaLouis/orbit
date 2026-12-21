"""OWNER: Member 4. Score and sort candidates.

STUB: score = word-match ratio x importance x confidence.
TODO: add recency, boost memories confirmed by the user, penalize old ones.
A candidate that matches fewer than half of the query words is dropped (this is what makes
the tool able to say "I don't know").
"""
from __future__ import annotations

from ....shared.text import keyword_set, tokenize
from ....shared.types import Memory, RecalledMemory

MIN_MATCH_RATIO = 0.5


def rank(query: str, candidates: list[Memory]) -> list[RecalledMemory]:
    qwords = set(tokenize(query))
    if not qwords:
        return []
    ranked = []
    for m in candidates:
        ratio = len(qwords & keyword_set(m.text)) / len(qwords)
        if ratio < MIN_MATCH_RATIO:
            continue
        ranked.append(RecalledMemory(memory=m, score=ratio * (0.5 + m.importance / 2) * m.confidence))
    return sorted(ranked, key=lambda r: r.score, reverse=True)
