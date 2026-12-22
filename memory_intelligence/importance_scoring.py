
def calculate_importance(fact):

    score = 0
    text = fact.lower()

    # Important project decisions
    if "decided" in text or "chosen" in text:
        score += 6

    # Project requirements
    if "must" in text or "requirement" in text:
        score += 3

    # Deadlines and dates
    if "deadline" in text or "date" in text:
        score += 3

    # Technology and project information
    if "project uses" in text or "will use" in text:
        score += 3

    return min(score, 10)
