
import re


def extract_subject_value(fact):

    text = fact.lower().strip()
    text = re.sub(r'[.!?,]', '', text)

    # Detect technology decisions
    technology = re.search(
        r"(?:decided to use|will use|uses|using|chosen)\s+([a-z0-9.+#-]+)",
        text
    )

    if technology:
        return "technology", technology.group(1)

    # Detect project deadlines
    deadline = re.search(
        r"(?:project\s+)?deadline\s*(?:is|:)\s*(.+)",
        text
    )

    if deadline:
        return "deadline", deadline.group(1).strip()

    # Detect project names
    name = re.search(
        r"project name\s*(?:is|:)\s*(.+)",
        text
    )

    if name:
        return "project_name", name.group(1).strip()

    return None, None


def find_contradiction(new_fact, existing_memories):

    new_subject, new_value = extract_subject_value(new_fact)

    if new_subject is None:
        return None

    for memory in existing_memories:

        old_subject, old_value = extract_subject_value(memory)

        if old_subject == new_subject and old_value != new_value:
            return memory

    return None

import re


def extract_subject_value(fact):

    text = fact.lower().strip()
    text = re.sub(r'[.!?,]', '', text)

    # Detect technology decisions
    technology = re.search(
        r"(?:decided to use|will use|uses|using|chosen)\s+([a-z0-9.+#-]+)",
        text
    )

    if technology:
        return "technology", technology.group(1)

    # Detect project deadlines
    deadline = re.search(
        r"(?:project\s+)?deadline\s*(?:is|:)\s*(.+)",
        text
    )

    if deadline:
        return "deadline", deadline.group(1).strip()

    # Detect project names
    name = re.search(
        r"project name\s*(?:is|:)\s*(.+)",
        text
    )

    if name:
        return "project_name", name.group(1).strip()

    return None, None


def find_contradiction(new_fact, existing_memories):

    new_subject, new_value = extract_subject_value(new_fact)

    if new_subject is None:
        return None

    for memory in existing_memories:

        old_subject, old_value = extract_subject_value(memory)

        if old_subject == new_subject and old_value != new_value:
            return memory

    return None
