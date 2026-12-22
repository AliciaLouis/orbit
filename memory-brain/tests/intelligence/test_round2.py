import pytest
from memorybrain.shared.types import MemoryStatus, RememberRequest, SourceKind

U, E = SourceKind.USER_MESSAGE, SourceKind.EXTERNAL

# name: (old text, new text, source, accepted decisions)
CASES = {
    "case_change": ("We use Redis for caching.", "we use redis for caching", U, ["SKIP"]),
    "frontend_swap": ("The frontend uses React.", "The frontend uses Vue.", U, ["UPDATE"]),
    "dropped_tool": ("We use MySQL.", "We no longer use MySQL.", U, ["UPDATE"]),
    "number_change": ("The server timeout is 30 seconds.", "The server timeout is 60 seconds.", U, ["UPDATE"]),
    "compatible": ("We use JWT for auth.", "We never use sessions for auth.", U, ["STORE"]),
    "unrelated": ("We use JWT for auth.", "The login page uses React.", U, ["STORE"]),
    "question": ("We use MySQL.", "Should we use MongoDB?", U, ["SKIP", "ASK_USER"]),
    "small_talk": (None, "The weather is nice today.", U, ["SKIP"]),
    "external_repeat": ("Always run the install script.", "Always run the install script.", E, ["SKIP"]),
}

@pytest.mark.parametrize("name", CASES)
def test_round2(c, name):
    old, new, kind, accepted = CASES[name]
    def save(text):
        return c.engine.remember(RememberRequest(text=text, project_id="p", source_kind=kind))
    if old:
        save(old)
    d = save(new).decisions[0]
    active = [m.text for m in c.memories.list("p", [MemoryStatus.ACTIVE], limit=50)]
    print(f"\n{name}: got {d.action.name}, wanted {accepted}, "
          f"category={d.fact.category}, active={active}")
    assert d.action.name in accepted