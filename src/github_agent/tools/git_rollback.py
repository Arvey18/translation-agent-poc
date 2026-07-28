from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git

# Rollback is only ever meant to apply to a dedicated run branch, never a shared one.
PROTECTED_BRANCHES = {"dev", "test", "master", "main"}


def git_rollback(local_repo_path: str, target_commit: str, auth: GitAuth | None = None) -> dict[str, Any]:
    """Hard-reset the current branch to target_commit (the last known-good commit).

    Refuses to run on a protected branch (dev/test/master/main) - rollback restores
    the run branch to its last stable state, no partial key patching.
    """
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    current_branch = run_git(repo_path, auth, "rev-parse", "--abbrev-ref", "HEAD")
    if current_branch in PROTECTED_BRANCHES:
        raise RuntimeError(f"refusing to rollback protected branch: {current_branch}")

    run_git(repo_path, auth, "reset", "--hard", target_commit)
    new_head = run_git(repo_path, auth, "rev-parse", "HEAD")
    return {"ok": True, "branch": current_branch, "reset_to": target_commit, "head": new_head}


__all__ = ["PROTECTED_BRANCHES", "git_rollback"]
