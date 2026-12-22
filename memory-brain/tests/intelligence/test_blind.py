import pytest
from memorybrain.shared.types import RememberRequest

CASES = [
    ("We use Django.", "We switched to FastAPI.", "UPDATE"),
    ("The deadline is 5 May.", "The deadline is 9 May.", "UPDATE"),
    ("Server A timeout is 30 seconds.", "Server B timeout is 60 seconds.", "STORE"),
    ("We use MySQL.", "We use Redis for caching.", "STORE"),
    (None, "Perhaps we will adopt Docker.", "ASK_USER"),
    (None, "The release is in May.", "STORE"),
    (None, "I had coffee this morning.", "SKIP"),
]

@pytest.mark.parametrize("old,new,expected", CASES)
def test_blind(c, old, new, expected):
    def save(text):
        return c.engine.remember(RememberRequest(text=text, project_id="p"))
    if old:
        save(old)
    d = save(new).decisions[0]
    print(d.action.name, "-", d.reason)
    assert d.action.name == expected