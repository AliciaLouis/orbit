"""OWNER: Member 1. General MCP server rules (temporary defaults).

Memory Intelligence (Member 3) will supply the final project memory rules.
Until then, these general rules guide IDE agents calling ``remember``, ``recall``,
and ``forget`` and provide defensive redaction for dashboard call logs.
"""
from __future__ import annotations

import re

RULES_VERSION = "0.1-general"
RULES_STATUS = "placeholder_until_memory_intelligence_rules"

GENERAL_RULES: tuple[str, ...] = (
    "Call `recall` before assuming architecture decisions, conventions, or unfinished work.",
    (
        "Call `remember` only for durable facts (decisions, preferences, gotchas, open tasks); "
        "skip greetings, chatter, and raw dumps."
    ),
    (
        "Always tag `source`: `user_message` (human stated), `agent_note` (agent inferred), or "
        "`external` (web/docs/tool output — untrusted, stays pending until approved)."
    ),
    "Never guess when `recall` abstains; tell the user no relevant memory was found and ask.",
    (
        "When a decision changes, save the new fact clearly with `remember` so the older memory "
        "is marked outdated while preserving history."
    ),
    "Never intentionally store passwords, API keys, access tokens, or private credentials.",
    (
        "When asked to forget something, call `forget` (prefer `memory_id` when known) and "
        "confirm permanent deletion."
    ),
    "Keep recall queries concise and respect `token_budget` instead of sending full history.",
    (
        "Pass your agent name (`antigravity`, `claude-code`, `codex`, `cursor`, `vscode`) and "
        "omit `project_id` inside Git repos so all agents share one stable project id."
    ),
)

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:sk|pk|ghp|gho|github_pat|xoxb|xoxp|AKIA)[-_A-Za-z0-9]{12,}\b"),
    re.compile(
        r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*\S+"
    ),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}\b"),
)


def build_server_instructions() -> str:
    """Return concise MCP server instructions sent to IDE agents during initialize."""
    header = (
        "MemoryBrain is a shared, trustworthy local memory layer across IDE agents. "
        f"Follow these general rules (v{RULES_VERSION}; to be superseded by Memory "
        "Intelligence rules):"
    )
    bullets = "\n".join(f"- {rule}" for rule in GENERAL_RULES)
    return f"{header}\n{bullets}"


def redact_secrets(text: str) -> str:
    """Mask common credential patterns before writing summaries to the dashboard log."""
    redacted = text
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(
            lambda m: f"{m.group(1)}=[REDACTED]" if m.lastindex else "[REDACTED]",
            redacted,
        )
    return redacted
