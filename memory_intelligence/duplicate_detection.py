
def normalize(text):
    # Convert to lowercase and remove punctuation
    return "".join(
        char for char in text.lower() if char.isalnum() or char.isspace()
    ).strip()


def is_duplicate(new_fact, existing_memories):

    new_fact = normalize(new_fact)

    for memory in existing_memories:
        if new_fact == normalize(memory):
            return True

    return False
