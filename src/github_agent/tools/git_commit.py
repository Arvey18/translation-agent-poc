from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git


def git_commit(
    local_repo_path: str,
    message: str,
    auth: GitAuth | None = None,
    add_all: bool = True,
    paths: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Stage changes and commit. No-ops (ok=False) if nothing is staged to commit."""
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    if add_all:
        run_git(repo_path, auth, "add", "-A")
    elif paths:
        run_git(repo_path, auth, "add", *paths)

    staged = run_git(repo_path, auth, "diff", "--cached", "--name-only")
    if not staged.strip():
        return {"ok": False, "committed": False, "reason": "nothing staged to commit"}

    run_git(repo_path, auth, "commit", "-m", message)
    commit_sha = run_git(repo_path, auth, "rev-parse", "HEAD")
    return {"ok": True, "committed": True, "commit_sha": commit_sha, "message": message}


__all__ = ["git_commit"]
