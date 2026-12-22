"""OWNER: Member 1. Work out which project the agent is in.

Priority order for resolving a project id:
1. Explicit ``project_id`` passed by the caller.
2. Normalized Git ``origin`` remote URL (or first configured remote) as ``<slug>-<hash8>``.
   This stays identical across HTTPS/SSH URL formats and folder renames.
3. Git root commit hash for local repos with no remote (also survives folder renames).
4. Git repository top-level path hash (for freshly initialized repos with no commits yet).
5. Current directory name + path hash as a safe non-git fallback.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

_SCP_REMOTE_RE = re.compile(r"^(?:[^@/\s]+@)?(?P<host>[^:/\s]{2,}):(?P<path>.+)$")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_GIT_TIMEOUT_SECONDS = 2.0


def _slugify(value: str, max_len: int = 32) -> str:
    slug = _NON_ALNUM_RE.sub("-", value.lower()).strip("-")
    return slug[:max_len].strip("-") or "project"


def _short_hash(value: str, length: int = 8) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:length]


def normalize_git_remote(url: str) -> str:
    """Normalize HTTPS, SSH, or SCP-style git remote URLs without leaking credentials."""
    raw = url.strip()
    if not raw:
        return ""

    if "://" in raw:
        parts = urlsplit(raw)
        host = (parts.hostname or "").lower()
        if parts.port is not None:
            host = f"{host}:{parts.port}"
        path = parts.path.strip("/")
        if host:
            normalized = f"{host}/{path}" if path else host
        else:
            # file:///path/to/repo.git
            normalized = path
    else:
        match = _SCP_REMOTE_RE.match(raw)
        if match:
            host = match.group("host").lower()
            path = match.group("path").strip("/")
            normalized = f"{host}/{path}"
        else:
            # Local filesystem remote path
            normalized = raw.replace("\\", "/").strip("/")

    normalized = normalized.rstrip("/")
    if normalized.lower().endswith(".git"):
        normalized = normalized[:-4]
    return normalized.lower().rstrip("/")


def project_id_from_remote(url: str) -> str:
    """Build a readable, collision-resistant project id from a git remote URL."""
    normalized = normalize_git_remote(url)
    if not normalized:
        return "default"
    repo_name = normalized.rsplit("/", 1)[-1]
    return f"{_slugify(repo_name)}-{_short_hash(normalized)}"


def _run_git(args: list[str], cwd: Path) -> str | None:
    """Run a read-only git command safely, returning stripped stdout or None."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=_GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = proc.stdout.strip()
    return output or None


def _get_git_remote_url(cwd: Path) -> str | None:
    origin = _run_git(["remote", "get-url", "origin"], cwd)
    if origin:
        return origin
    remotes_output = _run_git(["remote"], cwd)
    if not remotes_output:
        return None
    remotes = sorted(line.strip() for line in remotes_output.splitlines() if line.strip())
    if not remotes:
        return None
    return _run_git(["remote", "get-url", remotes[0]], cwd)


def resolve_project_id(explicit: str | None = None, cwd: str | Path | None = None) -> str:
    """Resolve a stable project id from an explicit override, git metadata, or directory."""
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()

    try:
        start_dir = Path(cwd).resolve() if cwd is not None else Path.cwd().resolve()
    except OSError:
        return "default"

    remote_url = _get_git_remote_url(start_dir)
    if remote_url:
        return project_id_from_remote(remote_url)

    toplevel = _run_git(["rev-parse", "--show-toplevel"], start_dir)
    if toplevel:
        root_commit_output = _run_git(["rev-list", "--max-parents=0", "HEAD"], start_dir)
        if root_commit_output:
            # First line is the earliest root commit; stays stable if folder is renamed.
            first_root = root_commit_output.splitlines()[-1].strip()
            if first_root:
                return f"git-{first_root[:12].lower()}"
        norm_top = toplevel.replace("\\", "/").rstrip("/")
        return f"{_slugify(Path(toplevel).name)}-{_short_hash(norm_top.lower())}"

    norm_dir = str(start_dir).replace("\\", "/").rstrip("/")
    if not start_dir.name:
        return "default"
    return f"{_slugify(start_dir.name)}-{_short_hash(norm_dir.lower())}"
