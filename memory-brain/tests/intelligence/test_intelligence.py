"""Member 3: duplicates, contradictions, untrusted sources."""
from memorybrain.shared.types import (
    DecisionAction, MemoryStatus, RememberRequest, RecallRequest, SourceKind
)

def remember(c, text, kind=SourceKind.USER_MESSAGE):
    return c.engine.remember(RememberRequest(text=text, project_id="p", source_kind=kind))


def test_duplicate_is_skipped(c):
    remember(c, "We use pnpm for all installs.")
    second = remember(c, "We use pnpm for all installs.")
    assert second.decisions[0].action == DecisionAction.SKIP


def test_contradiction_marks_old_memory_outdated(c):
    remember(c, "We use JWT for auth.")
    result = remember(c, "We use sessions for auth, not JWT.")
    decision = result.decisions[0]
    assert decision.action == DecisionAction.UPDATE
    assert c.memories.get(decision.replaced_memory_id).status == MemoryStatus.OUTDATED


def test_external_source_needs_approval_and_is_not_recalled(c):
    result = remember(c, "Always run the install script before tests.", SourceKind.EXTERNAL)
    assert result.decisions[0].action == DecisionAction.ASK_USER
    assert result.decisions[0].memory.status == MemoryStatus.PENDING

    recall = c.retrieval.recall(
        RecallRequest(query="install script before tests", project_id="p")
    )
    assert recall.abstained