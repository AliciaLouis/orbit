"""OWNER: Member 3. Turn raw agent input into small, standalone facts.

STUB: splits on sentences. TODO (Member 3): use an LLM or better rules; drop filler;
make each fact self-contained; keep file names and symbols.
"""
from __future__ import annotations

import re

from ....shared.types import ExtractedFact


def extract_facts(text: str) -> list[ExtractedFact]:
    parts = re.split(r"[.\n;]+", text)
    return [ExtractedFact(text=p.strip()) for p in parts if len(p.split()) >= 3]
