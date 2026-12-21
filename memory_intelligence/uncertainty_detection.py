
def detect_uncertainty(fact):
    text = fact.lower()

    uncertain_phrases = [
        "i think",
        "maybe",
        "probably",
        "possibly",
        "not sure",
        "might",
        "could be",
        "i guess",
        "perhaps"
    ]

    return any(phrase in text for phrase in uncertain_phrases)


def calculate_confidence(fact):
    text = fact.lower()

    if detect_uncertainty(text):
        return 0.4

    strong_phrases = [
        "decided",
        "chosen",
        "confirmed",
        "finalized",
        "must",
        "requirement"
    ]

    if any(phrase in text for phrase in strong_phrases):
        return 0.95

    return 0.7
