from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git, run_git_allow_failure


def _local_branch_exists(repo_path: Path, auth: GitAuth, branch: str) -> bool:
    check = run_git_allow_failure(repo_path, auth, "show-ref", "--verify", f"refs/heads/{branch}")
    return check.returncode == 0


def git_create_branch(
    local_repo_path: str,
    branch_name: str,
    base_ref: str,
    auth: GitAuth | None = None,
) -> dict[str, Any]:
    """Create branch_name from base_ref, or check it out if it already exists locally.

    Reusing an existing branch avoids resetting prior work from an earlier run.
    """
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    created = not _local_branch_exists(repo_path, auth, branch_name)
    if created:
        run_git(repo_path, auth, "checkout", "-b", branch_name, base_ref)
    else:
        run_git(repo_path, auth, "checkout", branch_name)

    current = run_git(repo_path, auth, "rev-parse", "--abbrev-ref", "HEAD")
    return {"ok": True, "branch": current, "base_ref": base_ref, "created": created}


__all__ = ["git_create_branch"]
