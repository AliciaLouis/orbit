<<<<<<< HEAD
from memorybrain.shared.types import (
    ForgetRequest,
    RememberRequest,
    SourceKind,
)
=======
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
>>>>>>> 9a669aeaa810c257d35916408cbc267a23e8686a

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
