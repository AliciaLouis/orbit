
"""OWNER: Member 3. Extract meaningful facts from agent input."""

from __future__ import annotations

import re

from ....shared.types import ExtractedFact


def extract_facts(text: str) -> list[ExtractedFact]:
    if not text or not text.strip():
        return []

    protected_text = text.strip()

    # Protect common abbreviations.
    protected_text = re.sub(
        r"\b(Dr|Mr|Mrs|Ms|Prof)\.",
        lambda m: m.group(1) + "<DOT>",
        protected_text,
        flags=re.IGNORECASE,
    )

    # Protect e.g. and i.e.
    protected_text = re.sub(
        r"\b(e|i)\.(g|e)\.",
        lambda m: m.group(1) + "<DOT>" + m.group(2) + "<DOT>",
        protected_text,
        flags=re.IGNORECASE,
    )

    # Protect punctuation inside inline code.
    def protect_code(match):
        code = match.group(0)
        return (
            code.replace(";", "<CODE_SEMI>")
                .replace(".", "<CODE_DOT>")
                .replace("!", "<CODE_EXCL>")
                .replace("?", "<CODE_QUEST>")
        )

    protected_text = re.sub(r"`[^`]*`", protect_code, protected_text)

    # Split sentences, newlines and semicolon-separated statements.
    parts = re.split(r"(?<=[.!?])\s+|[\n;]+", protected_text)

    facts = []

    for part in parts:
        fact = part.strip()

        # Restore protected punctuation.
        fact = (
            fact.replace("<DOT>", ".")
                .replace("<CODE_SEMI>", ";")
                .replace("<CODE_DOT>", ".")
                .replace("<CODE_EXCL>", "!")
                .replace("<CODE_QUEST>", "?")
        )

        if len(fact.split()) < 2:
            continue

        if fact.lower() in {"okay", "thank you", "thanks", "hello"}:
            continue

        facts.append(ExtractedFact(text=fact))

    return facts
