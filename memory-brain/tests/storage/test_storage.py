"""Member 2: storage and deletion behave correctly."""
from memorybrain.shared.types import ForgetRequest, RememberRequest, SourceKind


def test_forget_removes_memory_index_source_and_history_text(c):
    c.engine.remember(RememberRequest(text="Staging database host is db-staging-7.",
                                      project_id="p", source_kind=SourceKind.USER_MESSAGE))
    memory = c.memories.list("p")[0]
    result = c.deletion.forget(ForgetRequest(project_id="p", query="staging database host"))
    assert result.deleted_ids == [memory.id]
    assert c.memories.get(memory.id) is None
    assert c.conn.execute("SELECT COUNT(*) FROM memory_keyword").fetchone()[0] == 0
    assert c.conn.execute("SELECT COUNT(*) FROM source").fetchone()[0] == 0
    for event in c.history.list_for_memory(memory.id):
        assert event.old_text is None and event.new_text is None
