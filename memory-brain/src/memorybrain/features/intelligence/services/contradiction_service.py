"""OWNER: Member 3. Find contradictions by comparing the same attribute."""

from __future__ import annotations

import re

from ....shared.text import keyword_set
from ....shared.types import Category, ExtractedFact, Memory

_CATEGORIES = {Category.DECISION, Category.PREFERENCE}

# Recognised attributes. Facts about different attributes are not contradictions.
_ATTRIBUTES = {
    "authentication": {"auth", "authentication", "login"},
    "backend": {"backend", "server"},
    "frontend": {"frontend", "client", "ui"},
    "database": {"database", "db", "sql"},
    "cache": {"cache", "caching"},
    "language": {"language", "programming"},
    "framework": {"framework"},
    "storage": {"storage"},
    "deployment": {"deployment", "deploy"},
    "testing": {"testing", "tests"},
    "api": {"api"},
    "hosting": {"hosting", "host"},
}


def _find_attribute(text: str) -> str | None:
    # Extract words without punctuation so "auth." matches "auth".
    words = set(re.findall(r"[a-z0-9_]+", text.lower()))

    for attribute, terms in _ATTRIBUTES.items():
        if words.intersection(terms):
            return attribute

    return None


def _extract_values(text: str, attribute: str) -> set[str]:
    # Remove explicitly negated values, e.g. "not JWT".
    cleaned = re.sub(r"\bnot\s+\w+", "", text.lower())

    words = keyword_set(cleaned)

    # Remove attribute terms and common decision wording.
    ignored = {
        "use", "using", "used", "choose", "chose", "prefer",
        "always", "never", "for", "with", "instead", "rather",
    }

    words -= ignored
    words -= _ATTRIBUTES[attribute]

    return words


def find_contradiction(
    fact: ExtractedFact,
    existing: list[Memory],
) -> Memory | None:
    if fact.category not in _CATEGORIES:
        return None

    new_attribute = _find_attribute(fact.text)

    # Without a recognisable attribute, avoid guessing.
    if new_attribute is None:
        return None

    new_values = _extract_values(fact.text, new_attribute)

    if not new_values:
        return None

    for memory in existing:
        if memory.category not in _CATEGORIES:
            continue

        old_attribute = _find_attribute(memory.text)

        # Different attributes cannot be treated as contradictions.
        if old_attribute != new_attribute:
            continue

        old_values = _extract_values(memory.text, old_attribute)

        # Same attribute, different values.
        if old_values and old_values.isdisjoint(new_values):
            return memory

    return None
