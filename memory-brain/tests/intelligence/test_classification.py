import pytest

from memorybrain.shared.types import Category
from memorybrain.features.intelligence.services.classification_service import classify


@pytest.mark.parametrize("text, expected", [
    ("We decided to use Python.", Category.DECISION),
    ("We use PostgreSQL.", Category.DECISION),
    ("I prefer Python.", Category.PREFERENCE),
    ("Always use virtual environments.", Category.PREFERENCE),
    ("We need to finish testing.", Category.TASK),
    ("The next step is deployment.", Category.TASK),
    ("Careful, this API fails sometimes.", Category.GOTCHA),
    ("This bug breaks authentication.", Category.GOTCHA),
    ("The API uses Flask.", Category.FACT),
    ("The project deadline is Friday.", Category.FACT),
])
def test_classification_rules(text, expected):
    assert classify(text) == expected
