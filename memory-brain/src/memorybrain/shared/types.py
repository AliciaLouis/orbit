"""SHARED CONTRACT: data types used by every feature.

Changing this file needs approval from ALL four members (see CODEOWNERS).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class MemoryStatus(str, Enum):
    ACTIVE = "active"      # used in recall
    OUTDATED = "outdated"  # replaced by a newer memory (kept for history)
    PENDING = "pending"    # waiting for user approval (never recalled)


class Category(str, Enum):
    DECISION = "decision"
    PREFERENCE = "preference"
    FACT = "fact"
    TASK = "task"
    GOTCHA = "gotcha"
    OTHER = "other"


class SourceKind(str, Enum):
    USER_MESSAGE = "user_message"  # the human said it: highest trust
    AGENT_NOTE = "agent_note"      # the agent concluded it: medium trust
    EXTERNAL = "external"          # web page, document, tool output: untrusted


class DecisionAction(str, Enum):
    STORE = "store"
    UPDATE = "update"      # replaces an older, contradicting memory
    SKIP = "skip"          # duplicate or not worth keeping
    ASK_USER = "ask_user"  # needs approval before it becomes active


# ---------------------------------------------------------------- stored records
@dataclass
class Source:
    id: str
    project_id: str
    kind: SourceKind
    agent: str
    raw_text: str
    created_at: str = field(default_factory=now_iso)


@dataclass
class Memory:
    id: str
    project_id: str
    text: str
    category: Category = Category.OTHER
    status: MemoryStatus = MemoryStatus.ACTIVE
    confidence: float = 0.5   # 0..1, how sure we are it is true
    importance: float = 0.5   # 0..1, how useful it is to recall
    source_id: str | None = None
    supersedes_id: str | None = None
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)


@dataclass
class MemoryEvent:
    """One line of history. For deleted memories the text fields are wiped."""
    id: str
    memory_id: str
    project_id: str
    event: str  # created | pending | approved | outdated | edited | deleted
    actor: str = "system"
    old_text: str | None = None
    new_text: str | None = None
    at: str = field(default_factory=now_iso)


# ------------------------------------------------------------- tool requests/results
@dataclass
class RememberRequest:
    text: str
    project_id: str
    agent: str = "unknown"
    source_kind: SourceKind = SourceKind.USER_MESSAGE


@dataclass
class ExtractedFact:
    text: str
    category: Category = Category.OTHER
    importance: float = 0.5
    confidence: float = 0.5


@dataclass
class MemoryDecision:
    action: DecisionAction
    fact: ExtractedFact
    reason: str
    memory: Memory | None = None          # the memory that was written, if any
    replaced_memory_id: str | None = None  # set when action == UPDATE


@dataclass
class RememberResult:
    decisions: list[MemoryDecision] = field(default_factory=list)


@dataclass
class RecallRequest:
    query: str
    project_id: str
    token_budget: int = 1500


@dataclass
class RecalledMemory:
    memory: Memory
    score: float


@dataclass
class RecallResult:
    memories: list[RecalledMemory] = field(default_factory=list)
    tokens_used: int = 0
    token_budget: int = 0
    dropped_for_budget: int = 0  # relevant memories that did not fit

    @property
    def abstained(self) -> bool:
        """True when nothing relevant was found: the agent should say 'I don't know'."""
        return not self.memories


@dataclass
class ForgetRequest:
    project_id: str
    query: str | None = None
    memory_id: str | None = None


@dataclass
class ForgetResult:
    deleted_ids: list[str] = field(default_factory=list)


@dataclass
class Conflict:
    old_memory_id: str
    new_memory_id: str
    reason: str
