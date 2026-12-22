
import pytest

from memorybrain.shared.types import MemoryStatus, RememberRequest, SourceKind

U, E = SourceKind.USER_MESSAGE, SourceKind.EXTERNAL

CASES = [
    ("The API uses Flask.", "The API does not use Flask.", U, "UPDATE"),
    ("Accuracy is 89.5%.", "Accuracy is 94.2%.", U, "UPDATE"),
    ("We use PostgreSQL.", "Our database is Postgres.", U, "SKIP"),
    ("Project A uses Python.", "Project B uses Java.", U, "STORE"),
    ("Deadline is Friday.", "Deadline is Monday.", E, "ASK_USER"),
    (None, "We might migrate to MongoDB.", U, "ASK_USER"),
    ("We use MySQL.", "We might switch to MongoDB.", U, "ASK_USER"),
    ("We use MySQL.", "We use MongoDB.", U, "UPDATE"),
]


@pytest.mark.parametrize("old,new,kind,expected", CASES)
def test_case(c, old, new, kind, expected):
    if old:
        c.engine.remember(
            RememberRequest(text=old, project_id="p", source_kind=U)
        )

    result = c.engine.remember(
        RememberRequest(text=new, project_id="p", source_kind=kind)
    )

    decision = result.decisions[0]

    active = [
        memory.text
        for memory in c.memories.list(
            "p", [MemoryStatus.ACTIVE], limit=50
        )
    ]

    print(decision.action.name, decision.fact.category,
          decision.fact.confidence, active)

    assert decision.action.name == expected
