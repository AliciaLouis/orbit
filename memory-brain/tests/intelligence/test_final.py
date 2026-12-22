
import pytest
from memorybrain.shared.types import RememberRequest

CASES = [
    ("The project uses Python 3.11.", "The project uses Python 3.12.", "UPDATE"),
    ("Project A uses MySQL.", "Project B uses MongoDB.", "STORE"),
    ("The backend is written in Java.", "We rewrote the backend in Go.", "UPDATE"),
    ("We use JWT for auth.", "Auth is handled with JWT.", "SKIP"),
    (None, "I ate lunch an hour ago.", "SKIP"),
    (None, "The coffee ordering API is broken.", "STORE"),
    (None, "We must not commit API keys.", "STORE"),
]

@pytest.mark.parametrize("old,new,expected", CASES)
def test_final(c, old, new, expected):
    def save(text):
        return c.engine.remember(
            RememberRequest(text=text, project_id="p")
        )

    if old:
        save(old)

    d = save(new).decisions[0]
    print(d.action.name, "-", d.reason)
    assert d.action.name == expected
