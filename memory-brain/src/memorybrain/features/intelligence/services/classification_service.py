"""OWNER: Member 3. Decide the category of a fact.

STUB: keyword rules. TODO: improve, or use an LLM with a fixed label set.
"""
from __future__ import annotations

import re

from ....shared.types import Category

_RULES = [
    (Category.DECISION, r"\b(decid|chose|choose|switch|migrat|we use|using)\w*"),
    (Category.PREFERENCE, r"\b(prefer|always|never|like|dislike)\w*"),
    (Category.TASK, r"\b(todo|need to|next step|must|should)\b"),
    (Category.GOTCHA, r"\b(careful|gotcha|fails?|bug|broken|workaround)\w*"),
]


def classify(text: str) -> Category:
    for category, pattern in _RULES:
        if re.search(pattern, text.lower()):
            return category
    return Category.FACT
