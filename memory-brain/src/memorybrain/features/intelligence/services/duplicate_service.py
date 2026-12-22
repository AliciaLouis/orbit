"""OWNER: Member 3. Detect duplicates without confusing changed technologies."""

from __future__ import annotations

import re

from ....shared.text import jaccard, keyword_set
from ....shared.types import Memory

DUPLICATE_THRESHOLD = 0.55

_TECHNOLOGIES = {
    "python", "java", "javascript", "typescript", "c", "cpp",
    "react", "angular", "vue", "flask", "django", "fastapi",
    "node", "redis", "postgresql", "mysql", "mongodb",
    "sqlite", "pnpm", "npm", "yarn", "jwt", "sessions",
    "oauth", "firebase", "supabase",
}


def _technology_values(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    values = set(words).intersection(_TECHNOLOGIES)

    # Exclude values explicitly negated, e.g. "not JWT".
    for match in re.finditer(r"\bnot\s+([a-z0-9_]+)", text.lower()):
        values.discard(match.group(1))

    return values


def find_duplicate(text: str, existing: list[Memory]) -> Memory | None:
    words = keyword_set(text)

    if not words:
        return None

    new_tech = _technology_values(text)

    for memory in existing:
        old_words = keyword_set(memory.text)
        old_tech = _technology_values(memory.text)

        if not old_words:
            continue

        # Different technologies or an explicitly replaced technology
        # must not be treated as duplicates.
        if old_tech and new_tech and old_tech.isdisjoint(new_tech):
            continue

        if jaccard(words, old_words) >= DUPLICATE_THRESHOLD:
            return memory

    return None
