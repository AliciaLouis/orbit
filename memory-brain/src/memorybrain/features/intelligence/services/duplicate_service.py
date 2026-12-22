"""Detect duplicates without confusing changed values."""

from __future__ import annotations

import re
from collections import Counter

from ....shared.text import jaccard, keyword_set
from ....shared.types import Memory


DUPLICATE_THRESHOLD = 0.55

_TECHNOLOGIES = {
    "python", "java", "javascript", "typescript", "c", "cpp",
    "react", "angular", "vue", "flask", "django", "fastapi",
    "node", "redis", "postgresql", "postgres", "mysql",
    "mongodb", "mongo", "sqlite", "pnpm", "npm", "yarn",
    "jwt", "sessions", "oauth", "firebase", "supabase",
}

_TECH_ALIASES = {
    "postgres": "postgresql",
    "mongo": "mongodb",
}

_GENERIC_WORDS = {
    "the", "a", "an", "we", "they", "it", "is", "are",
    "use", "uses", "using", "used", "for", "of", "in",
    "on", "to", "and", "or", "with", "handles", "handle",
    "separately", "all", "our", "their", "this", "that",
}


def _technology_values(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    values = set(words).intersection(_TECHNOLOGIES)

    values = {
        _TECH_ALIASES.get(value, value)
        for value in values
    }

    for match in re.finditer(
        r"\b(?:not|never)\s+(?:use\s+)?([a-z0-9_]+)",
        text.lower(),
    ):
        negated = match.group(1)
        values.discard(_TECH_ALIASES.get(negated, negated))

    for match in re.finditer(
        r"\bno\s+longer\s+use\s+([a-z0-9_]+)",
        text.lower(),
    ):
        negated = match.group(1)
        values.discard(_TECH_ALIASES.get(negated, negated))

    return values


def _comparison_words(text: str) -> set[str]:
    words = keyword_set(text)

    ignored = {
        "use", "uses", "using", "used",
        "our", "database", "db", "sql",
    }

    words = {
        _TECH_ALIASES.get(word, word)
        for word in words
    }

    return words - ignored


def _repeated_values(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    counts = Counter(words)

    return {
        word for word, count in counts.items()
        if count >= 2 and word not in _GENERIC_WORDS
    }


def _numeric_values(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?%?", text))


def find_duplicate(text: str, existing: list[Memory]) -> Memory | None:
    words = _comparison_words(text)

    if not words:
        return None

    new_tech = _technology_values(text)
    new_values = _repeated_values(text)
    new_numbers = _numeric_values(text)

    for memory in existing:
        old_words = _comparison_words(memory.text)
        old_tech = _technology_values(memory.text)
        old_values = _repeated_values(memory.text)
        old_numbers = _numeric_values(memory.text)

        if not old_words:
            continue

        # Different known technologies are not duplicates.
        if old_tech and new_tech and old_tech.isdisjoint(new_tech):
            continue

        # Different identifying values are not duplicates.
        if old_values and new_values and old_values.isdisjoint(new_values):
            continue

        # Different numerical values may represent an actual change.
        if old_numbers and new_numbers and old_numbers.isdisjoint(new_numbers):
            continue

        if jaccard(words, old_words) >= DUPLICATE_THRESHOLD:
            return memory

    return None