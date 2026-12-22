
def classify_fact(fact):

    text = fact.lower()

    if any(word in text for word in ["deadline", "date"]):
        return "deadline"

    if any(word in text for word in ["decided", "chosen", "will use", "project uses"]):
        return "decision"

    if any(word in text for word in ["must", "requirement"]):
        return "requirement"

    return "general"
