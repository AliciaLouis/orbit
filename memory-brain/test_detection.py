from memorybrain.shared.types import Memory, Category, ExtractedFact
from memorybrain.features.intelligence.services.duplicate_service import find_duplicate
from memorybrain.features.intelligence.services.contradiction_service import find_contradiction

def memory(text, category=Category.DECISION):
    return Memory(
        id="old001",
        project_id="test",
        text=text,
        category=category
    )

print("\n========== DUPLICATE DETECTION ==========")

duplicate_cases = [
    ("Exact duplicate",
     "We use pnpm for all installs.",
     "We use pnpm for all installs."),

    ("Paraphrased duplicate",
     "We use Python for backend development.",
     "Python is used for backend development."),

    ("Different technology",
     "We use Python for backend development.",
     "We use Java for backend development.")
]

for name, old, new in duplicate_cases:
    result = find_duplicate(new, [memory(old)])
    print(name, "->", "DETECTED" if result else "NOT DETECTED")

print("\n========== CONTRADICTION DETECTION ==========")

contradiction_cases = [
    ("Genuine contradiction",
     "We use JWT for auth.",
     "We use sessions for auth, not JWT."),

    ("Different attributes",
     "We use Python for backend development.",
     "We use Python for frontend development.")
]

for name, old, new in contradiction_cases:
    fact = ExtractedFact(text=new, category=Category.DECISION)
    result = find_contradiction(fact, [memory(old)])
    print(name, "->", "FLAGGED" if result else "NOT FLAGGED")

print("\n========== EXISTING INTEGRATION TESTS ==========")
