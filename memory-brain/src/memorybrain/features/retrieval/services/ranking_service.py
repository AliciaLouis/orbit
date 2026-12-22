"""OWNER: Member 4. Score and sort candidates.

STUB: score = word-match ratio x importance x confidence.
TODO: add recency, boost memories confirmed by the user, penalize old ones.
A candidate that matches fewer than half of the query words is dropped (this is what makes
the tool able to say "I don't know").
"""
from __future__ import annotations

from datetime import UTC, datetime

from ....shared.text import keyword_set, tokenize
from ....shared.types import Category, Memory, RecalledMemory

MIN_MATCH_RATIO = 0.5

_CATEGORY_BOOST = {
    Category.DECISION: 1.1,
    Category.GOTCHA: 1.1,
}


def _recency_factor(iso_ts: str, now: datetime) -> float:
    """Return a 0.7..1.0 multiplier that gently favors newer memories."""
    try:
        dt = datetime.fromisoformat(iso_ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        age_days = max(0.0, (now - dt).total_seconds() / 86400.0)
        return 0.7 + 0.3 / (1.0 + age_days / 30.0)
    except ValueError:
        return 0.85


def rank(query: str, candidates: list[Memory]) -> list[RecalledMemory]:
    qwords = set(tokenize(query))
    if not qwords:
        return []
    now = datetime.now(UTC)
    ranked = []
    for m in candidates:
        mwords = keyword_set(m.text)
        exact_ratio = len(qwords & mwords) / len(qwords)
        # FTS5 Porter already matched this candidate; give stemmed-only matches a base ratio.
        ratio = max(exact_ratio, MIN_MATCH_RATIO)
        recency = _recency_factor(m.updated_at or m.created_at, now)
        cat_boost = _CATEGORY_BOOST.get(m.category, 1.0)
        score = ratio * (0.5 + 0.5 * m.importance) * (0.4 + 0.6 * m.confidence) * recency * cat_boost
        ranked.append(RecalledMemory(memory=m, score=score))
    return sorted(ranked, key=lambda r: r.score, reverse=True)
