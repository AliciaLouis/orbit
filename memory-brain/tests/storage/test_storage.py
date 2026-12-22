from memorybrain.shared.types import (
    ForgetRequest,
    RememberRequest,
    SourceKind,
)

def test_forget_by_memory_id(c):
    c.engine.remember(RememberRequest(
        text="We use Redis for caching.",
        project_id="p"
    ))

    memory = c.memories.list("p")[0]

    result = c.deletion.forget(ForgetRequest(
        project_id="p",
        memory_id=memory.id
    ))

    assert result.deleted_ids == [memory.id]
    assert c.memories.get(memory.id) is None


def test_forget_by_memory_id(c):
    c.engine.remember(RememberRequest(
        text="We use Redis for caching.",
        project_id="p"
    ))

    memory = c.memories.list("p")[0]

    result = c.deletion.forget(ForgetRequest(
        project_id="p",
        memory_id=memory.id
    ))

    assert result.deleted_ids == [memory.id]
    assert c.memories.get(memory.id) is None