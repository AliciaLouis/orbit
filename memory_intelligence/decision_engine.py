
from datetime import datetime, timezone

from fact_extraction import extract_facts
from importance_scoring import calculate_importance
from classification import classify_fact
from duplicate_detection import is_duplicate
from contradiction_detection import find_contradiction
from uncertainty_detection import detect_uncertainty, calculate_confidence


def process_input(text, existing_memories=None, source="user_input"):

    if existing_memories is None:
        existing_memories = []

    # Copy existing memories so the original list is not modified
    known_memories = list(existing_memories)

    facts = extract_facts(text)
    results = []

    timestamp = datetime.now(timezone.utc).isoformat()

    for fact in facts:

        importance = calculate_importance(fact)
        category = classify_fact(fact)
        confidence = calculate_confidence(fact)

        # Check whether this fact is already known
        # Check uncertainty, contradiction and duplication
        uncertain = detect_uncertainty(fact)

        contradiction = find_contradiction(
            fact,
            known_memories
        )

        duplicate = is_duplicate(
            fact,
            known_memories
        )

# Decide what to do with the fact
        if uncertain:
            decision = "ASK"
            reason = "Information is uncertain and needs confirmation"

        elif contradiction is not None:
            decision = "UPDATE"
            reason = "Contradicts an existing memory"

        elif duplicate:
            decision = "SKIP"
            reason = "Duplicate memory"

        elif importance >= 6 and confidence >= 0.7:
            decision = "STORE"
            reason = "Important and sufficiently reliable information"

        elif importance >= 3:
            decision = "ASK"
            reason = "Information needs confirmation"

        else:
            decision = "SKIP"
            reason = "Low importance"

        results.append({
            "fact": fact,
            "importance": importance,
            "category": category,
            "confidence": confidence,
            "decision": decision,
            "reason": reason,
            "contradicts": contradiction,
            "source": source,
            "timestamp": timestamp
        })

        # Make newly accepted facts available for checking later facts
        if decision in ["STORE", "UPDATE"]:
            known_memories.append(fact)

    return results


if __name__ == "__main__":

    existing = [
        "We decided to use Flask for our project."
    ]

    new_input = "We decided to use Django for our project."

    for item in process_input(
        new_input,
        existing,
        source="project_discussion"
    ):
        print(item)
