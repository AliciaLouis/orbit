
from fact_extraction import extract_facts
from importance_scoring import calculate_importance
from classification import classify_fact
from duplicate_detection import is_duplicate


def process_input(text, existing_memories=None):

    if existing_memories is None:
        existing_memories = []

    facts = extract_facts(text)
    results = []

    for fact in facts:

        importance = calculate_importance(fact)
        category = classify_fact(fact)

        if is_duplicate(fact, existing_memories):
            decision = "SKIP"

        elif importance >= 6:
            decision = "STORE"

        elif importance >= 3:
            decision = "ASK"

        else:
            decision = "SKIP"

        results.append({
            "fact": fact,
            "importance": importance,
            "category": category,
            "decision": decision
        })

    return results


if __name__ == "__main__":

    user_input = """
    We decided to use Flask for our project.
    The project deadline is January 15.
    I like blue colour.
    """

    output = process_input(user_input)

    for item in output:
        print(item)
