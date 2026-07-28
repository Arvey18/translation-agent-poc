from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git


def git_pull(local_repo_path: str, branch: str, auth: GitAuth | None = None, remote: str = "origin") -> dict[str, Any]:
    """Update local knowledge of remote/branch.

    Intentionally fetch-only (no merge/fast-forward): every other tool in this
    package works off refs like origin/<branch> rather than the local working
    branch, so merging here would only add unpredictable working-tree state.
    """
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()
    run_git(repo_path, auth, "fetch", remote, branch)
    ref = f"{remote}/{branch}"
    sha = run_git(repo_path, auth, "rev-parse", "--verify", ref)
    return {"ok": True, "remote": remote, "branch": branch, "ref": ref, "sha": sha}


__all__ = ["git_pull"]
