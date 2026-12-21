"""Member 2: storage, FTS5 indexing, pagination, history, and deletion tests."""
import pytest

from memorybrain.config import Settings
from memorybrain.container import build_container
from memorybrain.lib.db import init_db, transaction
from memorybrain.shared.errors import InvalidRequestError, NotFoundError
from memorybrain.shared.types import (
    Category,
    ForgetRequest,
    Memory,
    MemoryEvent,
    MemoryStatus,
    RememberRequest,
    Source,
    SourceKind,
    new_id,
)


def _add_memory(c, project_id="p", text="Sample fact", confidence=0.8, importance=0.6,
                status=MemoryStatus.ACTIVE, source_id=None, supersedes_id=None):
    return c.memories.add(Memory(
        id=new_id(), project_id=project_id, text=text, category=Category.FACT,
        status=status, confidence=confidence, importance=importance,
        source_id=source_id, supersedes_id=supersedes_id,
    ))


def test_forget_removes_memory_index_source_and_history_text(c):
    c.engine.remember(RememberRequest(text="Staging database host is db-staging-7.",
                                      project_id="p", source_kind=SourceKind.USER_MESSAGE))
    memory = c.memories.list("p")[0]
    result = c.deletion.forget(ForgetRequest(project_id="p", query="staging database host"))
    assert result.deleted_ids == [memory.id]
    assert c.memories.get(memory.id) is None
    assert c.conn.execute("SELECT COUNT(*) FROM memory_keyword").fetchone()[0] == 0
    assert c.conn.execute("SELECT COUNT(*) FROM memory_fts").fetchone()[0] == 0
    assert c.conn.execute("SELECT COUNT(*) FROM source").fetchone()[0] == 0
    for event in c.history.list_for_memory(memory.id):
        assert event.old_text is None and event.new_text is None


def test_forget_with_receipt_verifies_cleanup(c):
    c.engine.remember(RememberRequest(text="Staging API key rotates every Friday.",
                                      project_id="p", source_kind=SourceKind.USER_MESSAGE))
    memory = c.memories.list("p")[0]
    receipt = c.deletion.forget_with_receipt(
        ForgetRequest(project_id="p", query="staging api key rotates")
    )
    assert receipt.deleted_ids == [memory.id]
    assert receipt.deleted_source_ids == [memory.source_id]
    assert receipt.redacted_history_rows >= 1
    assert receipt.verified is True
    assert receipt.remaining_issues == []


def test_forget_preserves_shared_source(c):
    src = c.sources.add(Source(
        id=new_id(), project_id="p", kind=SourceKind.USER_MESSAGE,
        agent="tester", raw_text="Fact one. Fact two.",
    ))
    m1 = _add_memory(c, text="Alpha deployment uses blue green.", source_id=src.id)
    m2 = _add_memory(c, text="Beta cache uses redis cluster.", source_id=src.id)

    r1 = c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=m1.id))
    assert r1.deleted_ids == [m1.id]
    assert r1.deleted_source_ids == []
    assert c.sources.get(src.id) is not None

    r2 = c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=m2.id))
    assert r2.deleted_ids == [m2.id]
    assert r2.deleted_source_ids == [src.id]
    assert c.sources.get(src.id) is None


def test_forget_redacts_cross_memory_outdated_reference(c):
    old_mem = _add_memory(c, text="We use PostgreSQL 15.")
    new_mem = _add_memory(c, text="We use PostgreSQL 16.", supersedes_id=old_mem.id)
    c.history.add(MemoryEvent(
        id=new_id(), memory_id=old_mem.id, project_id="p", event="outdated",
        actor="agent", old_text=old_mem.text, new_text=new_mem.text,
    ))
    receipt = c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=new_mem.id))
    assert receipt.deleted_ids == [new_mem.id]
    assert receipt.redacted_reference_rows == 1
    assert receipt.verified is True
    events = c.history.list_for_memory(old_mem.id)
    assert events[0].old_text == old_mem.text
    assert events[0].new_text is None


def test_forget_clears_supersedes_id_references(c):
    m1 = _add_memory(c, text="Old architecture decision.")
    m2 = _add_memory(c, text="New architecture decision.", supersedes_id=m1.id)
    c.deletion.forget(ForgetRequest(project_id="p", memory_id=m1.id))
    assert c.memories.get(m2.id).supersedes_id is None


def test_forget_is_atomic_on_failure(c, monkeypatch):
    c.engine.remember(RememberRequest(text="Atomic rollback test fact.",
                                      project_id="p", source_kind=SourceKind.USER_MESSAGE))
    memory = c.memories.list("p")[0]

    def boom(memory_id, *, commit=True):
        raise RuntimeError("simulated delete failure")

    monkeypatch.setattr(c.memories, "delete", boom)
    with pytest.raises(RuntimeError, match="simulated delete failure"):
        c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=memory.id))

    assert c.memories.get(memory.id) is not None
    events = c.history.list_for_memory(memory.id)
    assert len(events) == 1
    assert events[0].event == "created"
    assert events[0].new_text == memory.text


def test_forget_respects_project_isolation(c):
    m_other = _add_memory(c, project_id="other", text="Secret host db-other-9.")
    r_id = c.deletion.forget(ForgetRequest(project_id="p", memory_id=m_other.id))
    r_q = c.deletion.forget(ForgetRequest(project_id="p", query="secret host db-other-9"))
    assert r_id.deleted_ids == []
    assert r_q.deleted_ids == []
    assert c.memories.get(m_other.id) is not None


def test_list_pagination_and_confidence_filter(c):
    _add_memory(c, text="Low confidence fact.", confidence=0.2)
    m2 = _add_memory(c, text="Medium confidence fact.", confidence=0.6)
    m3 = _add_memory(c, text="High confidence fact.", confidence=0.9)
    _add_memory(c, text="Pending high confidence fact.", confidence=0.95,
                status=MemoryStatus.PENDING)

    active = c.memories.list("p", statuses=[MemoryStatus.ACTIVE])
    assert [m.id for m in active][:2] == [m3.id, m2.id]

    page = c.memories.list("p", statuses=[MemoryStatus.ACTIVE], limit=1, offset=1)
    assert [m.id for m in page] == [m2.id]

    filtered = c.memories.list("p", statuses=[MemoryStatus.ACTIVE], min_confidence=0.6)
    assert {m.id for m in filtered} == {m2.id, m3.id}


def test_fts5_search_sync_and_special_characters(c):
    m = _add_memory(c, text="Database host is db-alpha-1.")
    assert [r.id for r in c.memories.search_keywords("p", ["Database", "database"])] == [m.id]

    # Special FTS5 operators / punctuation must not raise OperationalError
    assert c.memories.search_keywords("p", ["NOT", "AND", "OR", 'foo"bar', "a:b", "-dash"]) == []

    # Update re-indexes both FTS5 and memory_keyword
    m.text = "Database host is db-beta-2."
    c.memories.update(m)
    assert c.memories.search_keywords("p", ["alpha"]) == []
    assert [r.id for r in c.memories.search_keywords("p", ["beta"])] == [m.id]
    kws = {
        r[0]
        for r in c.conn.execute(
            "SELECT keyword FROM memory_keyword WHERE memory_id = ?", (m.id,)
        )
    }
    assert "beta" in kws and "alpha" not in kws


def test_score_validation_and_missing_id_errors(c):
    with pytest.raises(ValueError):
        _add_memory(c, confidence=1.5)
    with pytest.raises(ValueError):
        _add_memory(c, importance=-0.1)
    with pytest.raises(ValueError):
        c.memories.list("p", min_confidence=2.0)

    missing = Memory(id="does-not-exist", project_id="p", text="Nope")
    with pytest.raises(NotFoundError):
        c.memories.update(missing)
    with pytest.raises(NotFoundError):
        c.memories.set_status("does-not-exist", MemoryStatus.OUTDATED)


def test_history_ordering_deterministic_within_same_second(c):
    ts = "2026-01-01T12:00:00+00:00"
    for ev in ("created", "edited", "outdated"):
        c.history.add(MemoryEvent(id=new_id(), memory_id="m1", project_id="p",
                                  event=ev, actor="tester", at=ts))
    assert [e.event for e in c.history.list_for_memory("m1")] == [
        "created", "edited", "outdated"
    ]
    assert [e.event for e in c.history.list_for_project("p")] == [
        "outdated", "edited", "created"
    ]


def test_file_backed_db_persistence_and_idempotent_migrations(tmp_path):
    db_path = tmp_path / "memory.db"
    c1 = build_container(Settings(db_path=str(db_path)))
    mode = c1.conn.execute("PRAGMA journal_mode").fetchone()[0]
    assert mode.lower() == "wal"
    m = _add_memory(c1, project_id="proj1", text="Persistent FTS5 memory record.")
    # Re-running migrations must be idempotent and not duplicate FTS5 rows
    init_db(c1.conn)
    assert c1.conn.execute("SELECT COUNT(*) FROM memory_fts").fetchone()[0] == 1
    c1.conn.close()

    c2 = build_container(Settings(db_path=str(db_path)))
    try:
        assert c2.memories.get(m.id).text == m.text
        assert [r.id for r in c2.memories.search_keywords("proj1", ["persistent"])] == [m.id]
        assert c2.projects.list_ids() == ["proj1"]
    finally:
        c2.conn.close()


def test_add_rejects_cross_project_source_id(c):
    src_other = c.sources.add(Source(
        id=new_id(), project_id="proj_b", kind=SourceKind.USER_MESSAGE,
        agent="tester", raw_text="Other project secret.",
    ))
    with pytest.raises(InvalidRequestError):
        _add_memory(c, project_id="proj_a", text="Borrowed source.", source_id=src_other.id)
    assert c.memories.list("proj_a") == []


def test_forget_redacts_repeated_occurrences_in_shared_source(c):
    secret = "Secret token is tok-999."
    sibling = "Public service port is 8080."
    src = c.sources.add(Source(
        id=new_id(), project_id="p", kind=SourceKind.USER_MESSAGE,
        agent="tester", raw_text=f"{secret} Note: {sibling} Repeat: {secret}",
    ))
    m1 = _add_memory(c, text=secret, source_id=src.id)
    m2 = _add_memory(c, text=sibling, source_id=src.id)

    receipt = c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=m1.id))
    assert receipt.deleted_ids == [m1.id]
    assert receipt.deleted_source_ids == []
    assert receipt.redacted_source_ids == [src.id]
    assert receipt.verified is True
    assert receipt.remaining_issues == []

    updated_src = c.sources.get(src.id)
    assert updated_src is not None
    assert secret not in updated_src.raw_text
    assert updated_src.raw_text.count("[REDACTED]") == 2
    assert sibling in updated_src.raw_text
    assert c.memories.get(m2.id) is not None


def test_verify_detects_remaining_cross_memory_history_reference(c, monkeypatch):
    old_mem = _add_memory(c, text="We use MySQL 8.")
    new_mem = _add_memory(c, text="We use PostgreSQL 16.", supersedes_id=old_mem.id)
    c.history.add(MemoryEvent(
        id=new_id(), memory_id=old_mem.id, project_id="p", event="outdated",
        actor="agent", old_text=old_mem.text, new_text=new_mem.text,
    ))
    monkeypatch.setattr(c.history, "redact_text_references", lambda *_args, **_kw: 0)

    receipt = c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=new_mem.id))
    assert receipt.verified is False
    assert any(f"history reference still present: {new_mem.id}" in i
               for i in receipt.remaining_issues)
    assert all(new_mem.text not in i for i in receipt.remaining_issues)


def test_nested_transaction_savepoint_and_rollback(c, monkeypatch):
    m_outer = _add_memory(c, text="Outer memory kept.")
    m_target = _add_memory(c, text="Target memory stays after rollback.")

    with transaction(c.conn):
        c.history.add(
            MemoryEvent(id=new_id(), memory_id=m_outer.id, project_id="p",
                        event="edited", actor="tester", new_text="outer edit"),
            commit=False,
        )
        # Inner failing savepoint rolls back only its own work
        with pytest.raises(RuntimeError, match="inner boom"):
            with transaction(c.conn):
                c.history.add(
                    MemoryEvent(id=new_id(), memory_id=m_target.id, project_id="p",
                                event="edited", actor="tester", new_text="inner edit"),
                    commit=False,
                )
                raise RuntimeError("inner boom")

        # Failing forget_with_receipt inside outer transaction rolls back via savepoint
        monkeypatch.setattr(
            c.memories, "delete", lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("del fail"))
        )
        with pytest.raises(RuntimeError, match="del fail"):
            c.deletion.forget_with_receipt(ForgetRequest(project_id="p", memory_id=m_target.id))

    assert [e.new_text for e in c.history.list_for_memory(m_outer.id)] == ["outer edit"]
    assert c.history.list_for_memory(m_target.id) == []
    assert c.memories.get(m_target.id) is not None
