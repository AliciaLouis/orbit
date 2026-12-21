"""OWNER: Member 3. Extract meaningful facts from agent input."""

from __future__ import annotations

import re

from ....shared.types import ExtractedFact


def extract_facts(text: str) -> list[ExtractedFact]:
    if not text or not text.strip():
        return []

    # Protect common abbreviations from sentence splitting.
    protected_text = re.sub(
        r"\b(Dr|Mr|Mrs|Ms|Prof)\.",
        lambda m: m.group(1) + "<DOT>",
        text.strip(),
        flags=re.IGNORECASE
    )

    # Split into sentences, newlines, and semicolon-separated statements.
    parts = re.split(r"(?<=[.!?])\s+|[\n;]+", protected_text)

    # Restore the abbreviation periods.
    parts = [part.replace("<DOT>", ".") for part in parts]

    facts = []

    for part in parts:
        fact = part.strip()

        # Ignore empty or very short fragments.
        if len(fact.split()) < 2:
            continue

        # Ignore conversational filler.
        if fact.lower() in {"okay", "thank you", "thanks", "hello"}:
            continue

        facts.append(ExtractedFact(text=fact))

    return facts