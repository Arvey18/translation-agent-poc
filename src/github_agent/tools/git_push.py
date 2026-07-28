from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git


def git_push(
    local_repo_path: str,
    branch: str,
    auth: GitAuth | None = None,
    remote: str = "origin",
    set_upstream: bool = True,
) -> dict[str, Any]:
    """Push branch to remote."""
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    args = ["push"]
    if set_upstream:
        args.append("-u")
    args.extend([remote, branch])
    run_git(repo_path, auth, *args)
    return {"ok": True, "remote": remote, "branch": branch, "set_upstream": set_upstream}


__all__ = ["git_push"]
