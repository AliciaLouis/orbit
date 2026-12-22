import pytest

from memorybrain.shared.types import Category, SourceKind
from memorybrain.features.intelligence.services.scoring_service import (
    score_importance,
    score_confidence,
)


@pytest.mark.parametrize("category, expected", [
    (Category.DECISION, 0.9),
    (Category.GOTCHA, 0.9),
    (Category.PREFERENCE, 0.8),
    (Category.TASK, 0.7),
    (Category.FACT, 0.6),
    (Category.OTHER, 0.3),
])
def test_importance_scores(category, expected):
    assert score_importance(category) == expected


@pytest.mark.parametrize("source, expected", [
    (SourceKind.USER_MESSAGE, 0.9),
    (SourceKind.AGENT_NOTE, 0.7),
    (SourceKind.EXTERNAL, 0.4),
])
def test_confidence_scores(source, expected):
    assert score_confidence(source) == expected


def test_uncertain_statement_reduces_confidence():
    assert score_confidence(SourceKind.USER_MESSAGE, "Maybe we use Python.") == 0.65


def test_confident_statement_keeps_original_score():
    assert score_confidence(SourceKind.USER_MESSAGE, "We use Python.") == 0.9
