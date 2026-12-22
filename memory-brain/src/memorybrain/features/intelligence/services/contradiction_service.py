
"""Detect contradictions between facts about the same attribute."""

from __future__ import annotations

import re

from ....shared.text import keyword_set
from ....shared.types import Category, ExtractedFact, Memory


_CATEGORIES = {
    Category.DECISION,
    Category.PREFERENCE,
    Category.FACT,
}

# Technology names mapped to the attributes they describe.
_TECH = {
    "mysql": "database",
    "postgresql": "database",
    "postgres": "database",
    "mongodb": "database",
    "mongo": "database",
    "redis": "cache",
    "flask": "framework",
    "django": "framework",
    "fastapi": "framework",
    "react": "frontend",
    "vue": "frontend",
    "angular": "frontend",
    "jwt": "authentication",
    "sessions": "authentication",
    "oauth": "authentication",
        "python": "language",
    "java": "language",
}

_TECH_CANONICAL = {
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "mongo": "mongodb",
    "mongodb": "mongodb",
}

_ATTRIBUTES = {
    "timeout": {"timeout"},
    "authentication": {"auth", "authentication"},
    "backend": {"backend", "server"},
    "frontend": {"frontend", "client", "ui", "page"},
    "database": {"database", "db", "sql"},
    "cache": {"cache", "caching"},
    "language": {"language", "programming"},
    "framework": {"framework"},
    "storage": {"storage"},
    "deployment": {"deployment", "deploy"},
    "testing": {"testing", "tests"},
    "api": {"api"},
    "hosting": {"hosting", "host"},
    "accuracy": {"accuracy"},
    "deadline": {"deadline"},
}


def _find_attribute(text: str) -> str | None:
    words = set(re.findall(r"[a-z0-9_]+", text.lower()))

    # Explicit attributes take priority.
    for attribute, terms in _ATTRIBUTES.items():
        if words.intersection(terms):
            return attribute

    # Otherwise infer the attribute from a known technology.
    for word in words:
        if word in _TECH:
            return _TECH[word]

    return None


def _technology_values(text: str) -> tuple[set[str], set[str]]:
    """Return positive and explicitly negated technology values."""
    cleaned = text.lower()
    words = set(re.findall(r"[a-z0-9_]+", cleaned))
    technologies = words.intersection(_TECH)

    positive = set()
    negative = set()

    for tech in technologies:
        canonical = _TECH_CANONICAL.get(tech, tech)

        pattern = (
            rf"\b(?:not|never)\s+(?:use\s+)?{re.escape(tech)}\b"
            rf"|\bno\s+longer\s+use\s+{re.escape(tech)}\b"
        )

        if re.search(pattern, cleaned):
            negative.add(canonical)
        else:
            positive.add(canonical)

    return positive, negative


def _extract_values(
    text: str,
    attribute: str,
) -> tuple[set[str], set[str]]:
    """Extract positive and negative values for an attribute."""

    positive_tech, negative_tech = _technology_values(text)
    cleaned = text.lower()

    # Compare programming languages together with their versions.
    if attribute == "language":
        version_match = re.search(
            r"\b(python|java)\s+(\d+(?:\.\d+)*)\b",
            cleaned,
        )

        if version_match:
            language = version_match.group(1)
            version = version_match.group(2)
            return {f"{language}:{version}"}, set()

    if positive_tech or negative_tech:
        return positive_tech, negative_tech

    # Extract numeric values for accuracy and timeout.
    if attribute in {"accuracy", "timeout"}:
        numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?", cleaned))
        return numbers, set()

    # Extract dates for deadlines.
    if attribute == "deadline":
        pattern = (
            r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
            r"|\b\d{1,2}\s+(?:january|february|march|april|may|june|july|"
            r"august|september|october|november|december)\b"
        )
        dates = set(re.findall(pattern, cleaned))
        return dates, set()

    words = keyword_set(cleaned)

    ignored = {
        "use", "uses", "using", "used", "choose", "chose",
        "prefer", "always", "never", "for", "with",
        "instead", "rather", "does", "not", "no",
        "longer", "seconds", "second",
    }

    words -= ignored
    words -= _ATTRIBUTES.get(attribute, set())

    return words, set()

def _subject(text: str) -> set[str]:
    """Identify an explicitly named server, project, or service."""
    return set(
        re.findall(
            r"\b(?i:server|project|service)\s+([A-Z0-9])\b",
            text
        )
    )


def find_contradiction(
    fact: ExtractedFact,
    existing: list[Memory],
) -> Memory | None:

    if fact.category not in _CATEGORIES:
        return None

    new_attribute = _find_attribute(fact.text)

    if new_attribute is None:
        return None

    new_positive, new_negative = _extract_values(
        fact.text, new_attribute
    )

    if not new_positive and not new_negative:
        return None

    for memory in existing:
        # Different servers/projects/services must not conflict.
        if _subject(fact.text) != _subject(memory.text):
            continue

        if memory.category not in _CATEGORIES:
            continue

        old_attribute = _find_attribute(memory.text)

        if old_attribute != new_attribute:
            continue

        old_positive, old_negative = _extract_values(
            memory.text, old_attribute
        )

        # A newly asserted value conflicts with a different old value.
        changed_value = (
            bool(new_positive)
            and bool(old_positive)
            and new_positive.isdisjoint(old_positive)
        )

        # Explicitly rejecting the old value is a contradiction.
        rejects_old_value = bool(old_positive & new_negative)

        # Reversing an earlier negative statement is also a contradiction.
        reverses_old_negation = bool(old_negative & new_positive)

        if changed_value or rejects_old_value or reverses_old_negation:
            return memory

    return None
