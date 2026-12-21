
import re

def extract_facts(text):
    # Split the input into individual sentences
    sentences = re.split(r'[.!?\n]+', text)

    facts = []

    # Keywords indicating potentially useful information
    keywords = [
        "decided", "project uses", "will use",
        "deadline", "project name", "we are using",
        "must", "requirement", "chosen"
    ]

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        # Select sentences containing relevant keywords
        if any(word in sentence.lower() for word in keywords):
            facts.append(sentence)

    return facts
