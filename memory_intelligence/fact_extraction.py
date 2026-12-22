
import re


def extract_facts(text):

    # Split input into individual sentences
    sentences = re.split(r'[.!?\n]+', text)

    facts = []

    # Keywords indicating useful or potentially uncertain information
    keywords = [
        "decided",
        "project uses",
        "will use",
        "deadline",
        "project name",
        "we are using",
        "must",
        "requirement",
        "chosen",
        "maybe",
        "probably",
        "possibly",
        "i think",
        "not sure",
        "might",
        "could be",
        "perhaps"
    ]

    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        # Keep sentences containing relevant keywords
        if any(word in sentence.lower() for word in keywords):
            facts.append(sentence)

    return facts
