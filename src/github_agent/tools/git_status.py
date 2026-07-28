from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git


def git_status(local_repo_path: str, auth: GitAuth | None = None, sample_limit: int = 10) -> dict[str, Any]:
    """Report current branch and working-tree change state (porcelain status)."""
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    branch = run_git(repo_path, auth, "rev-parse", "--abbrev-ref", "HEAD")
    status_lines = run_git(repo_path, auth, "status", "--porcelain").splitlines()
    changed_files = [line[3:] for line in status_lines if len(line) >= 4]

    return {
        "ok": True,
        "branch": branch,
        "has_changes": bool(changed_files),
        "changed_file_count": len(changed_files),
        "changed_files_sample": changed_files[: max(1, sample_limit)],
    }


__all__ = ["git_status"]
