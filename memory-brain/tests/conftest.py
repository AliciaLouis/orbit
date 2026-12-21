import pytest

from memorybrain.config import Settings
from memorybrain.container import build_container


@pytest.fixture
def c():
    return build_container(Settings(db_path=":memory:"))
