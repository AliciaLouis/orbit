"""OWNER: Member 1. Work out which project the agent is in.

STUB: use the explicit id, else the current folder name.
TODO: use the git remote URL or repo root hash so renaming a folder does not lose memory.
"""
from __future__ import annotations

import os


def resolve_project_id(explicit: str | None = None) -> str:
    return explicit or os.path.basename(os.getcwd()) or "default"
