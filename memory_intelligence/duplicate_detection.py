
import re
from difflib import SequenceMatcher


def normalize(text):
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    text = " ".join(text.split())

    # Standardise common phrases expressing the same decision
    replacements = {
        "we have chosen": "decided to use",
        "we chose": "decided to use",
        "we decided to use": "decided to use",
        "we will use": "decided to use",
        "we are using": "decided to use"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Remove common filler words
    text = text.replace(" for our project", "")
    text = text.replace(" for the project", "")

    return text


def similarity_score(text1, text2):
    return SequenceMatcher(
        None,
        normalize(text1),
        normalize(text2)
    ).ratio()


def is_duplicate(new_fact, existing_memories, threshold=0.80):
    for memory in existing_memories:
        score = similarity_score(new_fact, memory)

        if score >= threshold:
            return True

    return False
