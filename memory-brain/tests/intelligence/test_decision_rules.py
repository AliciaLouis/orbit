import pytest
from types import SimpleNamespace

from memorybrain.shared.types import DecisionAction, SourceKind
from memorybrain.features.intelligence.services.decision_service import decide


@pytest.mark.parametrize("text, expected", [
    ("We use Python.", DecisionAction.STORE),
    ("Maybe we use Python.", DecisionAction.ASK_USER),
    ("Should we use Python?", DecisionAction.ASK_USER),
    ("How are you?", DecisionAction.ASK_USER),
    ("The weather is nice.", DecisionAction.SKIP),
    ("I had coffee.", DecisionAction.SKIP),
    ("I drank tea today.", DecisionAction.SKIP),
])
def test_decision_rules(text, expected):
    action, reason = decide(SourceKind.USER_MESSAGE, None, None, text)
    assert action == expected


def test_external_source_needs_approval():
    action, reason = decide(SourceKind.EXTERNAL, None, None, "We use Python.")
    assert action == DecisionAction.ASK_USER


def test_duplicate_is_skipped():
    duplicate = SimpleNamespace(id="memory-1")
    action, reason = decide(
        SourceKind.USER_MESSAGE, duplicate, None, "We use Python."
    )
    assert action == DecisionAction.SKIP
    assert "memory-1" in reason
